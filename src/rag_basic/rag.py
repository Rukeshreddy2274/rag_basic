import sys
from pathlib import Path

import numpy as np
import requests

OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text:v1.5"
CHAT_MODEL = "qwen3.5:latest"
DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"  # src/docs, works from any cwd
TOP_K = 3

chunks = []            # text chunks, filled in main()
chunks_vectors = None  # numpy array: one embedding row per chunk


def embed(texts):
    response = requests.post(f"{OLLAMA}/api/embed", json={"model": EMBED_MODEL, "input": texts})
    response.raise_for_status()
    return np.array(response.json()["embeddings"])


def ask_llm(prompt):
    response = requests.post(
        f"{OLLAMA}/api/chat",
        json={"model": CHAT_MODEL, "stream": False,
              "messages": [{"role": "user", "content": prompt}]},
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def load_chunks(folder):
    result = []
    for file in sorted(folder.glob("*.md")):
        text = file.read_text(encoding="utf-8")
        result += [p.strip() for p in text.split("\n\n") if p.strip()]
    return result


def retrieve(query, k=TOP_K):
    q = embed([query])[0]
    q = q / np.linalg.norm(q)
    docs = chunks_vectors / np.linalg.norm(chunks_vectors, axis=1, keepdims=True)
    scores = docs @ q  # dot product of unit vectors = cosine similarity
    top = np.argsort(scores)[::-1][:k]
    return [(chunks[i], float(scores[i])) for i in top]


def build_prompt(question, hits):
    context = "\n\n---\n\n".join(chunk for chunk, _ in hits)
    return ("Answer only from the context below. "
            "If the answer is not in the context, say you don't know.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}\nAnswer:")


def answer(question):
    hits = retrieve(question)
    return ask_llm(build_prompt(question, hits)), hits


def main():
    global chunks, chunks_vectors
    if not DOCS_DIR.is_dir():
        sys.exit(f"Docs folder not found: {DOCS_DIR}. Create it and add .md files.")
    chunks = load_chunks(DOCS_DIR)
    if not chunks:
        sys.exit(f"No .md content found in {DOCS_DIR}. Add some markdown files.")
    try:
        chunks_vectors = embed(chunks)
        print(f"Indexed {len(chunks)} chunks from {DOCS_DIR}. Type 'exit' or 'quit' to stop.")
        while True:
            try:
                question = input("\nQuestion: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if question.lower() in ("exit", "quit"):
                break
            if not question:
                continue
            reply, hits = answer(question)
            print(f"\nAnswer: {reply}\n\nSources:")
            for chunk, score in hits:
                print(f"  [{score:.3f}] {chunk[:100].replace(chr(10), ' ')}...")
    except requests.ConnectionError:
        sys.exit(f"Error: cannot reach Ollama at {OLLAMA}. Is it running? Try `ollama serve`.")
    except requests.HTTPError as err:
        sys.exit(f"Error from Ollama: {err}. Check the models are pulled (`ollama list`).")


if __name__ == "__main__":
    main()