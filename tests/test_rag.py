from unittest.mock import MagicMock

import numpy as np
import pytest
import requests

from rag_basic import rag

# Fake embedding space: each known text maps to a fixed 2-D vector.
VECTORS = {
    "Cats purr when happy.": [1.0, 0.0],
    "Dogs bark at strangers.": [0.0, 1.0],
    "Why do cats purr?": [0.9, 0.1],
}


def fake_post(url, json):
    response = MagicMock()
    response.raise_for_status.return_value = None
    if url.endswith("/api/embed"):
        response.json.return_value = {"embeddings": [VECTORS[t] for t in json["input"]]}
    else:
        response.json.return_value = {
            "message": {"role": "assistant", "content": "They are happy."}
        }
    return response


@pytest.fixture
def ollama(monkeypatch):
    post = MagicMock(side_effect=fake_post)
    monkeypatch.setattr(rag.requests, "post", post)
    return post


@pytest.fixture
def docs(tmp_path):
    (tmp_path / "b.md").write_text("Dogs bark at strangers.\n", encoding="utf-8")
    (tmp_path / "a.md").write_text("Cats purr when happy.\n\n\n   \n", encoding="utf-8")
    (tmp_path / "ignored.txt").write_text("Not markdown.", encoding="utf-8")
    return tmp_path


def test_load_chunks_splits_on_blank_lines_and_skips_non_markdown(docs):
    assert rag.load_chunks(docs) == ["Cats purr when happy.", "Dogs bark at strangers."]


def test_embed_sends_model_and_texts(ollama):
    vectors = rag.embed(["Cats purr when happy."])
    assert vectors.shape == (1, 2)
    ollama.assert_called_once_with(
        f"{rag.OLLAMA}/api/embed",
        json={"model": rag.EMBED_MODEL, "input": ["Cats purr when happy."]},
    )


def test_build_index_stores_unit_vectors(ollama):
    index = rag.build_index(["Cats purr when happy.", "Dogs bark at strangers."])
    np.testing.assert_allclose(np.linalg.norm(index.vectors, axis=1), [1.0, 1.0])


def test_retrieve_ranks_by_cosine_similarity_and_limits_k(ollama):
    index = rag.build_index(["Dogs bark at strangers.", "Cats purr when happy."])
    hits = rag.retrieve(index, "Why do cats purr?", k=1)
    assert len(hits) == 1
    chunk, score = hits[0]
    assert chunk == "Cats purr when happy."
    assert score == pytest.approx(0.9 / np.hypot(0.9, 0.1))


def test_build_prompt_keeps_grounding_instruction_and_context():
    prompt = rag.build_prompt("Q?", [("chunk one", 0.9), ("chunk two", 0.5)])
    assert prompt.startswith(
        "Answer only from the context below. "
        "If the answer is not in the context, say you don't know."
    )
    assert "chunk one\n\n---\n\nchunk two" in prompt
    assert prompt.endswith("Question: Q?\nAnswer:")


def test_ask_llm_reads_ollama_message_content(ollama):
    assert rag.ask_llm("hi") == "They are happy."
    payload = ollama.call_args.kwargs["json"]
    assert payload["model"] == rag.CHAT_MODEL
    assert payload["stream"] is False
    assert payload["messages"] == [{"role": "user", "content": "hi"}]


def test_main_answers_and_prints_sources(ollama, docs, monkeypatch, capsys):
    questions = iter(["Why do cats purr?", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(questions))
    rag.main(docs)
    out = capsys.readouterr().out
    assert "Indexed 2 chunks" in out
    assert "Answer: They are happy." in out
    assert out.index("Cats purr when happy.") < out.index("Dogs bark at strangers.")


def test_main_exits_when_docs_folder_missing(tmp_path):
    with pytest.raises(SystemExit, match="Docs folder not found"):
        rag.main(tmp_path / "missing")


def test_main_exits_when_docs_folder_has_no_markdown(tmp_path):
    with pytest.raises(SystemExit, match=r"No \.md content"):
        rag.main(tmp_path)


def test_main_reports_unreachable_ollama(docs, monkeypatch):
    monkeypatch.setattr(rag.requests, "post", MagicMock(side_effect=requests.ConnectionError))
    with pytest.raises(SystemExit, match="cannot reach Ollama"):
        rag.main(docs)
