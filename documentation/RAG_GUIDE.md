# RAG From Scratch — Guide

A minimal Retrieval-Augmented Generation (RAG) pipeline in plain Python (`numpy` + `requests`) running fully locally on [Ollama](https://ollama.com). Code: [`src/rag_basic/rag.py`](../src/rag_basic/rag.py). Knowledge base: [`src/docs/`](../src/docs/).

Run it:

```powershell
uv run src\rag_basic\rag.py
```

Reference: *"How to Build RAG From Scratch in 50 Lines of Python – Full Tutorial"* by Tech With Tim — <https://www.youtube.com/watch?v=f9uAG3AQGWM>.

> **Source note:** the video transcript could not be downloaded (YouTube blocks caption export without a session token). Every statement about the video in this guide comes only from its **title, published description and chapter timestamps**. Anything else describes *this* repository's code.

---

## 1. What is RAG

Retrieval-Augmented Generation is a pattern where, before an LLM answers, you **retrieve** the most relevant pieces of your own documents and **paste them into the prompt** as context. The model then generates an answer grounded in that text instead of relying only on what it memorised during training. This lets a general model answer questions about private or recent data (handbooks, notes, PDFs) without retraining it. The video's description frames the problem the same way: a normal model can't answer *"what's the alarm code at my cafe?"* because that handbook was never in its training data, so it refuses or makes something up.

---

## 2. Architecture

There are two phases. **Indexing** runs once at startup; **querying** runs for every question.

### Mermaid

```mermaid
flowchart LR
    subgraph Indexing["Phase 1 — Indexing (once, in main)"]
        A[Docs<br/>src/docs/*.md] --> B[Chunking<br/>load_chunks: split on blank lines]
        B --> C[Embedding model<br/>embed → nomic-embed-text:v1.5]
        C --> D[(Vector store<br/>build_index → Index: unit vectors N×768)]
    end

    subgraph Query["Phase 2 — Query (per question)"]
        Q[Question] --> E[Embed question<br/>embed]
        E --> F[Cosine similarity top-k<br/>retrieve]
        D --> F
        F --> G[Prompt builder<br/>build_prompt]
        G --> H[LLM<br/>ask_llm → qwen3.5:latest]
        H --> I[Answer + sources]
    end
```

### ASCII

```
PHASE 1 — INDEXING (once at startup)
┌──────────────┐   ┌───────────────────┐   ┌──────────────────────┐   ┌──────────────────────────┐
│ Docs         │──▶│ Chunking          │──▶│ Embedding model      │──▶│ Vector store             │
│ src/docs/*.md│   │ load_chunks()     │   │ embed()              │   │ Index.vectors (N x 768)  │
└──────────────┘   │ split on "\n\n"   │   │ nomic-embed-text     │   │ build_index(), unit rows │
                   └───────────────────┘   └──────────────────────┘   └────────────┬─────────────┘
                                                                                   │
PHASE 2 — QUERY (every question)                                                   ▼
┌──────────┐   ┌──────────┐   ┌──────────────────────────┐   ┌────────────────┐   ┌────────────┐   ┌────────┐
│ Question │──▶│ embed()  │──▶│ retrieve()               │──▶│ build_prompt() │──▶│ ask_llm()  │──▶│ Answer │
└──────────┘   └──────────┘   │ cosine similarity, top-k │   │ grounded prompt│   │ qwen3.5    │   │+sources│
                              └──────────────────────────┘   └────────────────┘   └────────────┘   └────────┘
```

### Models used

| Role | Model (this repo) | Details (from `ollama show`) | Called via |
|---|---|---|---|
| Embedding | `nomic-embed-text:v1.5` | nomic-bert family, 137M params, F16, outputs 768-dim vectors | `POST /api/embed` |
| Chat / generation | `qwen3.5:latest` | qwen35 family, 9.7B params, Q4_K_M quantised | `POST /api/chat` |
| Alternative chat | `llama3.1:8b` | swap into `CHAT_MODEL` | `POST /api/chat` |

The video's description confirms it runs everything locally with open models and tags `#Ollama`, but it does **not** name the specific models used, so they may differ from the ones above.

---

## 3. Module-by-module breakdown

### 3.1 Config constants

- **Purpose:** one place to change endpoints, models, data location and retrieval depth.
- **Inputs/outputs:** none — module-level values.
- **Key lines:**
  ```python
  OLLAMA = "http://localhost:11434"
  EMBED_MODEL = "nomic-embed-text:v1.5"
  CHAT_MODEL = "qwen3.5:latest"
  DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
  TOP_K = 3

  @dataclass
  class Index:
      chunks: list[str]
      vectors: np.ndarray
  ```
- **Why it matters:** `DOCS_DIR` is resolved relative to the script file, not the current directory, so the program finds `src/docs` no matter where you launch it from. `Index` is the in-memory "vector store": row `i` of `index.vectors` is the unit-length embedding of `index.chunks[i]`. It is passed explicitly to `retrieve()` and `answer()` instead of living in module globals, which keeps the functions easy to test.

### 3.2 `embed(texts)`

- **Purpose:** turn text into vectors with the embedding model.
- **Input:** a list of strings. **Output:** `numpy` array of shape `(len(texts), 768)`.
- **Key lines:**
  ```python
  response = requests.post(f"{OLLAMA}/api/embed", json={"model": EMBED_MODEL, "input": texts})
  response.raise_for_status()
  return np.array(response.json()["embeddings"])
  ```
- **Why it matters:** used in **both** phases. Documents and questions must be embedded by the *same* model, otherwise their vectors live in different spaces and similarity is meaningless. Sending a list batches all chunks in one HTTP call.

### 3.3 Chunk loading — `load_chunks(folder)`

- **Purpose:** read every `*.md` file and split it into paragraphs.
- **Input:** a `Path` to the docs folder. **Output:** `list[str]` of non-empty chunks.
- **Key lines:**
  ```python
  for file in sorted(folder.glob("*.md")):
      result += [p.strip() for p in text.split("\n\n") if p.strip()]
  ```
- **Why it matters:** the chunk is the unit of retrieval. Too big → irrelevant text dilutes the prompt; too small → context is lost. Splitting on blank lines is the simplest paragraph-level strategy (see the limitation in §6).

### 3.4 `retrieve(index, query, k=TOP_K)`

- **Purpose:** find the `k` chunks most similar to the question.
- **Input:** an `Index`, question string, `k` (default 3). **Output:** list of `(chunk_text, score)` tuples, best first.
- **Key lines:**
  ```python
  # build_index(): normalise every chunk vector once, at indexing time
  return Index(chunks=chunks, vectors=normalize(embed(chunks)))

  # retrieve(): per question
  q = normalize(embed([query])[0])
  scores = index.vectors @ q  # cosine similarity
  top = np.argsort(scores)[::-1][:k]
  ```
- **Why it matters:** this *is* the "R" in RAG. With every vector at length 1, a single matrix-vector product `index.vectors @ q` gives the cosine similarity against all chunks at once — a brute-force vector search in one line. Normalising the chunks once in `build_index()` avoids repeating that work for every question.

### 3.5 Prompt building — `build_prompt(question, hits)`

- **Purpose:** combine instructions, retrieved context and the question into one prompt.
- **Input:** question, list of `(chunk, score)`. **Output:** prompt string.
- **Key lines:**
  ```python
  "Answer only from the context below."

  "If the answer is not in the context, say you don't know.\n\n"
  f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
  ```
- **Why it matters:** this is the *grounding* step. The instruction restricts the model to the supplied text and gives it an explicit "I don't know" escape, which is the main defence against hallucination. Chunks are separated by `---` so the model sees distinct passages.

### 3.6 `ask_llm(prompt)`

- **Purpose:** send the prompt to the chat model and return its reply.
- **Input:** prompt string. **Output:** reply string.
- **Key lines:**
  ```python
  json = {"model": CHAT_MODEL, "stream": False, "messages": [{"role": "user", "content": prompt}]}
  return response.json()["message"]["content"]
  ```
- **Why it matters:** the "G" in RAG. `stream: False` returns one JSON object. Note Ollama's native `/api/chat` returns `["message"]["content"]` — **not** the OpenAI-style `["choices"][0]...` shape.

### 3.7 `answer(index, question)`

- **Purpose:** the full query pipeline in one call.
- **Input:** an `Index` and a question. **Output:** `(reply, hits)` — the answer plus the sources used.
- **Key lines:**
  ```python
  hits = retrieve(index, question)
  return ask_llm(build_prompt(question, hits)), hits
  ```
- **Why it matters:** returning `hits` alongside the reply lets the UI show *which* chunks were used, so answers are auditable.

### 3.8 `main(docs_dir=DOCS_DIR)`

- **Purpose:** run indexing, then an interactive question loop.
- **Input:** the docs folder (defaults to `DOCS_DIR`; tests pass a temporary folder) and user input from the terminal. **Output:** printed answers, sources with scores; exit code 1 on errors.
- **Key lines:**
  ```python
  if not docs_dir.is_dir(): sys.exit(...)
  chunks = load_chunks(docs_dir)
  if not chunks: sys.exit(...)
  index = build_index(chunks)                    # indexing phase
  ...
  if question.lower() in ("exit", "quit"): break
  except requests.ConnectionError: sys.exit(f"Error: cannot reach Ollama at {OLLAMA}...")
  except requests.HTTPError as err: sys.exit(f"Error from Ollama: {err}...")
  ```
- **Why it matters:** indexing happens once, so each question only costs one query embedding plus one LLM call. The guards give clear messages for a missing/empty docs folder, Ollama not running, or a model that isn't pulled. Wrapping in `if __name__ == "__main__":` lets other code `import` the functions without starting the loop.

---

## 4. Tutorial mapping

Built **only from the video's published chapter timestamps** (the transcript was unavailable), so this maps chapter titles to code — not specific things said in the video.

| Timestamp | Chapter (from description) | Implemented by |
|---|---|---|
| 00:00 | Overview | — |
| 00:26 | The Problem | §1 of this guide |
| 01:18 | What is RAG | §1 of this guide |
| 02:03 | How it Works | §2 architecture diagram |
| 03:01 | TripleTen (sponsor) | — |
| 04:48 | Step 0 – Models | `OLLAMA`, `EMBED_MODEL`, `CHAT_MODEL` constants |
| 13:14 | Step 1 – Chunking | `load_chunks()` |
| 16:25 | Step 2 – Embedding | `embed()`, `build_index()` |
| 18:31 | Step 3 – Searching | `retrieve()` |
| 21:47 | Step 4 – Calling the LLM | `build_prompt()`, `ask_llm()`, `answer()` |
| 25:13 | Next Steps | §6 of this guide |

Additions beyond the "under 50 lines" scope stated in the description: `main()` with an input loop, source printing and error handling, plus type hints and an `Index` dataclass so the pipeline is testable (see `tests/test_rag.py`).

---

## 5. Key concepts

- **Embeddings** — a model maps text to a fixed-length vector (768 numbers here) so that texts with similar *meaning* end up close together, even if they share no words.
- **Cosine similarity** — the cosine of the angle between two vectors: `a·b / (|a||b|)`, ranging from −1 to 1. It compares direction (meaning), ignoring length. If both vectors are pre-normalised to length 1, it reduces to a plain dot product — which is why `retrieve` normalises first.
- **Chunking strategy** — how documents are cut into retrievable units. Here: paragraphs (split on blank lines). Alternatives: fixed token windows with overlap, sentence-based, or heading-aware/semantic splitting.
- **Top-k** — how many chunks to put into the prompt (`TOP_K = 3`). Higher k improves recall but adds noise and tokens; lower k is cheaper but may miss the answer.
- **Grounding** — constraining the model to answer from supplied context. **Hallucination** — the model producing fluent but unsupported claims. The prompt's "say you don't know" rule plus showing sources reduces and exposes hallucinations.

Observed in testing with `src/docs/handbook.md`:

| Question | Top score | Result |
|---|---|---|
| "What is the commitment for a material outage during the free beta?" | 0.857 | Correct answer quoted from the doc |
| "What is the alarm code?" / "Who won the 2018 FIFA World Cup?" | ≤ 0.533 | "I don't know" (correctly refused — not in docs) |
| "What are the success criteria for Week 1?" | 0.959 | "I don't know" — the top hit was **only the heading** `## 9. Success criteria for Week 1`; its body was a separate chunk. A concrete example of the chunking limitation below. |

---

## 6. Limitations and next steps

| Limitation | Effect | Next step |
|---|---|---|
| **No persistence** | All chunks are re-embedded on every start. | Cache vectors with `np.save` keyed by file hash, or use a vector DB. |
| **Naive chunking** | Headings get split from their content (see test above); long paragraphs aren't split. | Attach each heading to the following paragraphs; use size-capped chunks with overlap. |
| **No reranking** | The cosine top-k is final, even when a short heading outscores the real answer. | Retrieve top-20, then rerank with a cross-encoder or the LLM. |
| **Brute-force search** | `O(N)` per query — fine for thousands of chunks, not millions. | ANN indexes (HNSW/IVF) via FAISS, or vector DBs such as pgvector, Qdrant, Weaviate, Milvus, Chroma. |
| **Semantic-only retrieval** | Exact terms (IDs, codes, names) can be missed. | **Hybrid search**: combine BM25 keyword scores with vector scores. |
| **No score threshold** | Low-relevance chunks are still sent to the LLM. | Skip the LLM, or answer "I don't know", when the best score is below a tuned threshold. |
| **No task prefixes** | `nomic-embed-text` is trained to use `search_query:` / `search_document:` prefixes. | Prefix queries and chunks accordingly. |
| **No metadata / citations** | Sources show text but not file names. | Store `(file, chunk)` pairs and cite file names. |
| **No evaluation** | Quality is judged by eye. | Build a small Q&A test set; measure retrieval hit-rate and answer faithfulness. |

---

## 7. Interview prep

**1. What problem does RAG solve?**
LLMs only know their training data and can't see private or recent documents. RAG retrieves relevant passages at query time and supplies them as context, so the model can answer about your data without fine-tuning — and is less likely to invent facts.

**2. Walk through the pipeline.**
Indexing: load docs → chunk → embed each chunk → store vectors. Query: embed the question → cosine similarity against all chunk vectors → take top-k → build a grounded prompt → LLM generates the answer, and we show the sources.

**3. Why cosine similarity instead of Euclidean distance?**
Cosine compares direction (meaning) and ignores vector magnitude, which carries little semantic signal. On unit-normalised vectors, cosine and Euclidean distance give the same ranking, and cosine becomes a cheap dot product.

**4. Why normalise vectors before the dot product?**
`a·b = |a||b|cosθ`. Dividing each vector by its norm makes `|a| = |b| = 1`, so the dot product equals cosine similarity. With NumPy, `docs @ q` then scores every chunk in one vectorised operation.

**5. How do you choose chunk size?**
Trade-off: small chunks are precise but lose context; large chunks keep context but dilute relevance and cost tokens. Start with paragraph- or ~200–500-token chunks with some overlap, keep headings with their content, and tune using an evaluation set.

**6. How do you choose k?**
Balance recall against noise and context-window cost. Typical values are 3–10. A better pattern is to retrieve a larger k and rerank down to a few, optionally dropping results below a similarity threshold.

**7. How do you reduce hallucinations in RAG?**
Instruct the model to answer only from context and say "I don't know" otherwise; show sources; apply a relevance threshold; improve retrieval quality (chunking, hybrid search, reranking); and evaluate faithfulness.

**8. Embedding model vs chat model — why two models?**
The embedding model (137M params here) is small and fast and maps text to vectors for search. The chat model (9.7B here) is large and generates language. Each is specialised, and embedding every chunk with the big model would be slow and wasteful.

**9. When do you need a vector database?**
When the corpus is too large for brute-force search, needs to persist across restarts, needs filtering and metadata, concurrent access or incremental updates. They provide approximate nearest-neighbour indexes (e.g. HNSW). For a few thousand chunks, a NumPy array is fine.

**10. RAG vs fine-tuning?**
RAG adds *knowledge* that can be updated instantly by changing documents, and it can cite sources. Fine-tuning changes *behaviour or style* and bakes knowledge into weights, which is costly to update and can't cite. They are often combined.

### 30-second verbal explanation

> "RAG has two phases. At startup I read my markdown files, split them into paragraph chunks, and turn each chunk into a 768-dimensional vector with a local embedding model — that NumPy array is my vector store. When a question comes in, I embed it with the same model, normalise everything, and a single dot product gives cosine similarity against every chunk. I take the top three, put them into a prompt that says 'answer only from this context, otherwise say you don't know', and send it to a local LLM through Ollama. I print the answer together with the source chunks and their scores, so every answer is traceable. It's about 70 lines of Python with just NumPy and requests — no frameworks."
