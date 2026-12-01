# Project: rag_basic
Minimal RAG pipeline in Python 3.12 using only numpy and requests against local Ollama.

## Rules
- Use `uv` for everything: `uv sync`, `uv run`, `uv add <pkg>`. Never use pip directly.
- Do not add LangChain, LlamaIndex, FAISS or Chroma; keep the from-scratch design.
- All model settings live as constants at the top of `src/rag_basic/rag.py`.
- Tests go in `tests/`, use pytest, and must mock Ollama HTTP calls (no network).
- Keep the grounding instruction in `build_prompt()` unchanged unless the task says so.
- Update README.md when behaviour or configuration changes.
