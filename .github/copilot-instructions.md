# Project: rag_basic
Minimal RAG pipeline in Python 3.12 using only numpy and requests against local Ollama.

## Rules
- Use `uv` for everything: `uv sync`, `uv run`, `uv add <pkg>`. Never use pip directly.
- Core pipeline (`src/rag_basic/` outside `frameworks/`) stays from scratch: numpy + requests only. LangChain, LlamaIndex, FAISS, Chroma and LangGraph are allowed only in `src/rag_basic/frameworks/` as comparison implementations.
- All model settings live as constants at the top of `src/rag_basic/rag.py`.
- Tests go in `tests/`, use pytest, and must mock Ollama HTTP calls (no network).
- Run `uv run ruff check .`, `uv run ruff format --check .` and `uv run pytest -q` before committing; CI runs the same.
- Keep the grounding instruction in `build_prompt()` unchanged unless the task says so.
- Update README.md when behaviour or configuration changes.
