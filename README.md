# RAG From Scratch (Python + Ollama)

A minimal **Retrieval-Augmented Generation (RAG)** pipeline built from first principles in about 70 lines of Python.
It uses no LangChain, LlamaIndex, FAISS or Chroma. Only `numpy` and `requests` talk to local models running in [Ollama](https://ollama.com).

You ask a question in the terminal. The app finds the most relevant passages in your Markdown documents and sends them to a local LLM with a strict instruction to answer **only from that context**. It then prints the answer and the source chunks it used.

> Inspired by the tutorial *"How to Build RAG From Scratch in 50 Lines of Python"* (Tech With Tim): https://www.youtube.com/watch?v=f9uAG3AQGWM

---

## Table of contents

1. [What is RAG](#1-what-is-rag)
2. [Tech stack](#2-tech-stack)
3. [Project structure](#3-project-structure)
4. [Architecture](#4-architecture)
5. [Step-by-step flow](#5-step-by-step-flow)
6. [Module-by-module explanation](#6-module-by-module-explanation)
7. [Setup and run](#7-setup-and-run)
8. [Sample output](#8-sample-output)
9. [Configuration](#9-configuration)
10. [Key concepts](#10-key-concepts)
11. [Limitations and next steps](#11-limitations-and-next-steps)
12. [Interview explanation](#12-interview-explanation)

---

## 1. What is RAG

An LLM only knows what was in its training data, and it will often invent answers ("hallucinate") about things it has never seen.
**RAG** fixes this in two phases. Before any questions are asked, it **retrieves** the passages from your own documents that best match the question. It then **augments** the prompt with those passages, so the LLM **generates** an answer grounded in real text.
You don't need to retrain or fine-tune the model. To update its knowledge, you change the documents.

---

## 2. Tech stack

| Layer | Tool | Why it was chosen |
|---|---|---|
| Language | Python 3.12+ | Simple and readable, and the standard language for AI work |
| Package / env manager | [uv](https://docs.astral.sh/uv/) | Fast installs, a lockfile (`uv.lock`) for reproducible environments, and `uv run` without activating a virtualenv |
| Model runtime | [Ollama](https://ollama.com) (local, `http://localhost:11434`) | Runs models on your own machine, so it's free, private and needs no API key |
| Embedding model | `nomic-embed-text:v1.5` | Turns text into vectors that capture meaning |
| Chat (generation) model | `qwen3.5:latest` (`llama3.1:8b` also works) | Writes the final answer from the retrieved context |
| Math / vector store | `numpy` | Holds all chunk vectors in one in-memory array and does cosine similarity as a single matrix product |
| HTTP client | `requests` | Calls the Ollama REST endpoints `/api/embed` and `/api/chat` |
| Knowledge base | Markdown files in `src/docs/` | Plain text that's easy to edit and version in Git |

**Type of RAG:** naive (vanilla) RAG with *dense retrieval*. It uses embedding vectors, an exact brute-force cosine search, top-k selection and a single LLM call. There's no reranker, query rewriting or agent loop.

---

## 3. Project structure

```text
rag_basic/
├── src/
│   ├── docs/                  # Knowledge base: every *.md file here is indexed
│   │   └── handbook.md
│   └── rag_basic/
│       ├── __init__.py        # Exposes main() for the `rag-basic` command
│       └── rag.py             # The whole RAG pipeline (indexing + query + CLI loop)
├── tests/
│   └── test_rag.py            # pytest suite, Ollama HTTP calls mocked (no network)
├── documentation/
│   └── RAG_GUIDE.md           # In-depth guide with 10 interview Q&As
├── .github/workflows/ci.yml   # CI: ruff lint + format check + pytest on every push/PR
├── .pre-commit-config.yaml    # Same checks locally before each commit
├── pyproject.toml             # Project metadata, deps (numpy, requests), dev deps, ruff/pytest config
├── uv.lock                    # Exact pinned versions for reproducible installs
├── .python-version            # 3.12
└── README.md
```

---

## 4. Architecture

RAG has two phases. **Indexing** runs once at startup, and **Query** runs for every question.

```mermaid
flowchart LR
    subgraph Indexing["Phase 1 - Indexing (once at startup)"]
        A["Markdown docs<br/>src/docs/*.md"] --> B["Chunking<br/>split on blank lines<br/>load_chunks()"]
        B --> C["Embedding model<br/>nomic-embed-text<br/>embed()"]
        C --> D[("Vector store<br/>Index: chunks + unit vectors<br/>build_index()")]
    end

    subgraph Query["Phase 2 - Query (per question)"]
        Q["User question"] --> E["Embed question<br/>embed()"]
        E --> F["Cosine similarity<br/>top-k = 3<br/>retrieve()"]
        D -.-> F
        F --> G["Prompt builder<br/>context + question<br/>build_prompt()"]
        G --> H["LLM<br/>qwen3.5<br/>ask_llm()"]
        H --> I["Answer + source chunks"]
    end
```

ASCII version, for places where Mermaid doesn't render:

```text
PHASE 1: INDEXING (once)
 src/docs/*.md ──► load_chunks() ──► build_index(): embed() + normalize() ──► Index (numpy N x D)
   documents        split on "\n\n"   Ollama /api/embed      in-memory vector store
                                                                   │
PHASE 2: QUERY (each question)                                     │
 question ──► embed() ──► retrieve(): cosine similarity ◄──────────┘
                              │      → top-3 chunks + scores
                              ▼
                        build_prompt()  "Answer only from the context..."
                              │
                              ▼
                        ask_llm()  Ollama /api/chat
                              │
                              ▼
                        Answer + Sources printed
```

---

## 5. Step-by-step flow

What happens when you run `uv run src\rag_basic\rag.py`:

| # | Step | Function | What happens |
|---|---|---|---|
| 1 | Validate input | `main()` | Checks that `src/docs/` exists and has Markdown content. Otherwise it exits with a clear message. |
| 2 | Load and chunk | `load_chunks()` | Reads every `*.md` file and splits it into paragraphs on blank lines, which gives 28 chunks for `handbook.md`. |
| 3 | Embed chunks | `build_index()` → `embed()` | Sends all chunks to Ollama `/api/embed` in **one** batched request and gets back an `N x D` numpy array. |
| 4 | Store vectors | `build_index()` | Normalizes each row to length 1 once and keeps it with the chunk texts in an `Index`. This is the vector store. |
| 5 | Read question | `main()` | An input loop reads a question and stops on `exit` / `quit` / Ctrl+C. |
| 6 | Embed question | `retrieve()` → `embed()` | Turns the question into a vector in the same space as the chunks. |
| 7 | Similarity search | `retrieve()` | Normalizes the question vector, so a dot product with the unit chunk vectors equals cosine similarity, and scores all chunks in one matrix multiply. |
| 8 | Top-k | `retrieve()` | `np.argsort` sorts the scores, and the 3 best chunks are returned with their scores. |
| 9 | Build prompt | `build_prompt()` | Joins the retrieved chunks with `---` separators and wraps them with the grounding instruction and the question. |
| 10 | Generate | `ask_llm()` | Sends the prompt to Ollama `/api/chat` (non-streaming) and reads `["message"]["content"]`. |
| 11 | Show result | `main()` | Prints the answer and each source chunk with its similarity score. |

---

## 6. Module-by-module explanation

All of the code is in [`src/rag_basic/rag.py`](src/rag_basic/rag.py).

### 6.1 Configuration constants
```python
OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text:v1.5"
CHAT_MODEL = "qwen3.5:latest"
DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
TOP_K = 3
```
- **Purpose:** keep every setting you might change in one place.
- `DOCS_DIR` is resolved from the script's own location, so the app finds `src/docs` from any working directory.
- **Why it matters:** you can switch models or retrieval depth without touching the logic.

### 6.2 `embed(texts)` — text → vectors
- **Input:** a list of strings. **Output:** a numpy array with one row per text.
- **Key line:** `requests.post(f"{OLLAMA}/api/embed", json={"model": EMBED_MODEL, "input": texts})`
- **Why it matters:** it's used for both chunks and questions. Both must go through the **same** embedding model, or the vectors aren't comparable.

### 6.3 `load_chunks(folder)` — chunking
- **Input:** a folder path. **Output:** a list of non-empty paragraph strings.
- **Key line:** `[p.strip() for p in text.split("\n\n") if p.strip()]`
- **Why it matters:** retrieval returns chunks, not whole files. Chunk size decides how precise the context is: too big adds noise, and too small loses meaning.

### 6.4 `build_index(chunks)` and `Index` — the vector store
- **Input:** the chunk texts. **Output:** an `Index` dataclass holding `chunks` and `vectors` (row `i` is the unit-length embedding of `chunks[i]`).
- **Key line:** `Index(chunks=chunks, vectors=normalize(embed(chunks)))`
- **Why it matters:** normalizing once at index time means each query costs one matrix multiply. Passing the `Index` explicitly (instead of module globals) keeps the functions pure and easy to test.

### 6.5 `retrieve(index, query, k=TOP_K)` — semantic search
- **Input:** an `Index` and a question string. **Output:** a list of `(chunk, score)` tuples, best first.
- **Key lines:**
  ```python
  q = normalize(embed([query])[0])
  scores = index.vectors @ q  # cosine similarity for all chunks at once
  top = np.argsort(scores)[::-1][:k]
  ```
- **Why it matters:** this is the "R" in RAG. It finds chunks by **meaning** rather than by exact keywords.

### 6.6 `build_prompt(question, hits)` — augmentation
- **Input:** the question and the retrieved hits. **Output:** one prompt string.
- **Key instruction:** *"Answer only from the context below. If the answer is not in the context, say you don't know."*
- **Why it matters:** this is the "A" in RAG. Telling the model to stay inside the context and giving it a way out ("I don't know") is the main defence against hallucination.

### 6.7 `ask_llm(prompt)` — generation
- **Input:** a prompt string. **Output:** the model's reply text.
- **Key line:** `response.json()["message"]["content"]`. Ollama's native `/api/chat` doesn't use the OpenAI-style `choices` field.
- **Why it matters:** this is the "G" in RAG.

### 6.8 `answer(index, question)` — the pipeline
- **Input:** an `Index` and a question. **Output:** `(reply, hits)`.
- **Key line:** `return ask_llm(build_prompt(question, hits)), hits`
- **Why it matters:** retrieve → augment → generate in one call. The hits are returned too, so the answer can be **traced back to its sources**.

### 6.9 `main(docs_dir=DOCS_DIR)` — entry point and CLI
- Validates the docs folder, builds the index, and runs the question loop. `docs_dir` can be overridden (the tests use a temporary folder).
- **Error handling:**
  - missing or empty docs folder → clear message and exit
  - Ollama not running (`ConnectionError`) → "cannot reach Ollama… try `ollama serve`"
  - model not pulled (`HTTPError`) → "check the models are pulled (`ollama list`)"
- It runs only under `if __name__ == "__main__":`, so importing the module doesn't start the loop.

---

## 7. Setup and run

### Prerequisites
- Python 3.12+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Ollama](https://ollama.com/download), installed and running

### Steps
```powershell
# 1. Clone
git clone <your-repo-url>
cd rag_basic

# 2. Pull the models (one time)
ollama pull nomic-embed-text:v1.5
ollama pull qwen3.5:latest

# 3. Install dependencies from uv.lock
uv sync

# 4. Run
uv run src\rag_basic\rag.py      # or: uv run rag-basic
```

On macOS/Linux, use `src/rag_basic/rag.py`.

> **Corporate network / TLS errors?** If `uv` fails with a certificate error, add `--system-certs` (for example `uv sync --system-certs`) or set `UV_SYSTEM_CERTS=true` once.

### Development checks
Tests mock every Ollama call, so they run without Ollama or a network. CI runs the same three commands on every push and pull request.
```powershell
uv run pytest -q                # tests
uv run ruff check .             # lint
uv run ruff format --check .    # formatting
uv run pre-commit install       # optional: run these checks before every commit
```

### Use your own documents
Put any `*.md` files in `src/docs/` and restart the app. The index is rebuilt on every start.

---

## 8. Sample output

This is real output from this project, asking about `src/docs/handbook.md`:

```text
Indexed 28 chunks from ...\rag_basic\src\docs. Type 'exit' or 'quit' to stop.

Question: What is the free beta incident commitment?
Answer: The initial public commitment for a free beta is a status-page notice for a material outage and an incident summary within five business days.

Sources:
  [0.780] For a free beta, the initial public commitment is a status-page notice for a material outage and an ...
  [0.656] ### Service commitment...
  [0.547] | Measure | Initial target | Measurement | |---|---|---| | Availability | 99.5% over a rolling 30-da...
```

For a question the documents don't cover (for example *"Who won the 2018 FIFA World Cup?"*), the best match scored only about 0.50 and the model concluded it didn't know instead of answering from its own training data.

---

## 9. Configuration

Edit the constants at the top of `rag.py`:

| Constant | Default | Change it to… |
|---|---|---|
| `OLLAMA` | `http://localhost:11434` | point at a remote Ollama server |
| `EMBED_MODEL` | `nomic-embed-text:v1.5` | use another embedding model. All chunks are re-embedded on the next start. |
| `CHAT_MODEL` | `qwen3.5:latest` | use `llama3.1:8b` or any other pulled chat model |
| `DOCS_DIR` | `src/docs` | index a different folder |
| `TOP_K` | `3` | send more (more recall, more noise) or fewer chunks to the LLM |

---

## 10. Key concepts

- **Embedding:** a list of numbers that represents the meaning of a text. Texts with similar meanings get vectors that point in similar directions.
- **Cosine similarity:** the cosine of the angle between two vectors, from -1 to 1. Higher means more similar. After normalizing to unit length it equals a plain dot product, so `matrix @ vector` scores every chunk at once.
- **Chunking:** splitting documents into retrievable pieces. This project splits on blank lines, which is simple but can separate a heading from its body.
- **Top-k:** how many of the best-scoring chunks go into the prompt. This balances recall against noise and prompt length.
- **Grounding:** making the LLM answer only from the supplied context and say "I don't know" otherwise. This reduces **hallucination**, which is when a model produces confident, unsupported answers.
- **Vector store:** where the embeddings live. Here it's a numpy array in memory. In production it would be a vector database.

---

## 11. Limitations and next steps

| Limitation in this project | Production improvement |
|---|---|
| No persistence: everything is re-embedded on every start | Save vectors with `np.save` or use a vector DB (pgvector, Qdrant, Chroma, Pinecone) |
| Naive chunking: a heading can end up alone in a chunk, away from its content | Fixed-size chunks with overlap, or heading-aware / semantic chunking |
| Brute-force search over every chunk | Approximate nearest-neighbour indexes (HNSW, IVF) for millions of vectors |
| Dense retrieval only | **Hybrid search**: BM25 keyword search combined with vectors |
| No reranking | A cross-encoder reranker on the top 20 to pick the best 3 |
| No similarity threshold: weak matches still go to the LLM | Skip the LLM and answer "I don't know" when the top score is below a cutoff |
| Small local models can be verbose even when they refuse | Stricter system prompt, a larger model, or output post-processing |
| No evaluation | Measure retrieval hit rate and answer faithfulness, for example with RAGAS |

---

## 12. Interview explanation

### 30-second pitch
> "I built a RAG pipeline from scratch in Python using only numpy and requests, with local models in Ollama.
> At startup it splits Markdown docs into paragraph chunks and embeds them with `nomic-embed-text` into a numpy matrix, which acts as an in-memory vector store.
> For each question, it embeds the query, computes cosine similarity against every chunk with one normalized dot product, and takes the top 3.
> Those chunks go into a grounded prompt that tells the LLM to answer only from the context or say it doesn't know. The app then prints the answer with its sources, so every answer can be traced."

### Quick Q&A
**Why RAG instead of fine-tuning?** It's cheaper, you can update knowledge just by editing documents, and answers cite their sources. Fine-tuning changes the model's behaviour or style, but it's a poor way to store facts that change.

**Why normalize vectors before the dot product?** The dot product of unit vectors *is* cosine similarity. It compares direction (meaning) rather than vector length, and it lets one matrix multiply score every chunk.

**Why must chunks and queries use the same embedding model?** Each model has its own vector space. Vectors from different models can't be compared in any meaningful way.

**How do you reduce hallucination here?** With a grounding instruction, an explicit "I don't know" escape route, a small top-k so the context stays focused, and sources shown to the user. A similarity threshold would be the next step.

**How would you scale it?** Persist embeddings in a vector database with an ANN index, add hybrid search and a reranker, chunk with overlap, and serve it behind an API.

More questions and detailed answers are in [`documentation/RAG_GUIDE.md`](documentation/RAG_GUIDE.md).
