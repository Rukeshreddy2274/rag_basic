import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import requests

OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text:v1.5"
CHAT_MODEL = "qwen3.5:latest"
DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"  # src/docs, works from any cwd
TOP_K = 3

Hit = tuple[str, float]  # (chunk text, cosine similarity score)


@dataclass
class Index:
    """In-memory vector store: chunk texts and their unit-length embedding rows."""

    chunks: list[str]
    vectors: np.ndarray


def embed(texts: list[str]) -> np.ndarray:
    response = requests.post(f"{OLLAMA}/api/embed", json={"model": EMBED_MODEL, "input": texts})
    response.raise_for_status()
    return np.array(response.json()["embeddings"])


def normalize(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def ask_llm(prompt: str) -> str:
    response = requests.post(
        f"{OLLAMA}/api/chat",
        json={
            "model": CHAT_MODEL,
            "stream": False,
            "messages": [{"role": "user", "content": prompt}],
        },
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def load_chunks(folder: Path) -> list[str]:
    result: list[str] = []
    for file in sorted(folder.glob("*.md")):
        text = file.read_text(encoding="utf-8")
        result += [p.strip() for p in text.split("\n\n") if p.strip()]
    return result


def build_index(chunks: list[str]) -> Index:
    # Normalize once at index time so every query only needs one dot product.
    return Index(chunks=chunks, vectors=normalize(embed(chunks)))


def retrieve(index: Index, query: str, k: int = TOP_K) -> list[Hit]:
    q = normalize(embed([query])[0])
    scores = index.vectors @ q  # dot product of unit vectors = cosine similarity
    top = np.argsort(scores)[::-1][:k]
    return [(index.chunks[i], float(scores[i])) for i in top]


def build_prompt(question: str, hits: list[Hit]) -> str:
    context = "\n\n---\n\n".join(chunk for chunk, _ in hits)
    return (
        "Answer only from the context below. "
        "If the answer is not in the context, say you don't know.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
    )


def answer(index: Index, question: str) -> tuple[str, list[Hit]]:
    hits = retrieve(index, question)
    return ask_llm(build_prompt(question, hits)), hits


def main(docs_dir: Path = DOCS_DIR) -> None:
    if not docs_dir.is_dir():
        sys.exit(f"Docs folder not found: {docs_dir}. Create it and add .md files.")
    chunks = load_chunks(docs_dir)
    if not chunks:
        sys.exit(f"No .md content found in {docs_dir}. Add some markdown files.")
    try:
        index = build_index(chunks)
        print(f"Indexed {len(chunks)} chunks from {docs_dir}. Type 'exit' or 'quit' to stop.")
        while True:
            try:
                question = input("\nQuestion: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if question.lower() in ("exit", "quit"):
                break
            if not question:
                continue
            reply, hits = answer(index, question)
            print(f"\nAnswer: {reply}\n\nSources:")
            for chunk, score in hits:
                print(f"  [{score:.3f}] {chunk[:100].replace(chr(10), ' ')}...")
    except requests.ConnectionError:
        sys.exit(f"Error: cannot reach Ollama at {OLLAMA}. Is it running? Try `ollama serve`.")
    except requests.HTTPError as err:
        sys.exit(f"Error from Ollama: {err}. Check the models are pulled (`ollama list`).")


if __name__ == "__main__":
    main()
