"""Retriever'ın belge süzgeci (agent_h11'in bölüm süzgeci): süzgeçte başka belgenin parçası aday bile olmaz."""
from types import SimpleNamespace

from langchain_community.embeddings import DeterministicFakeEmbedding
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from rag import Retriever


def _retriever(retrieval):
    chunks = []
    for i, (source, text) in enumerate([
        ("a.pdf", "staj defteri teslim süresi on gündür"),
        ("b.pdf", "staj defteri teslim süresi beş gündür"),
        ("a.pdf", "devam zorunluluğu yüzde yetmiştir"),
        ("c.pdf", "staj defteri bölüm sekreterliğine verilir"),
    ]):
        chunks.append(Document(page_content=text, metadata={"source": source, "chunk_id": i}))
    store = FAISS.from_documents(chunks, DeterministicFakeEmbedding(size=16))
    cfg = SimpleNamespace(retrieval=retrieval, vector_k=4, bm25_k=4, rrf_k=60, reranker_model=None,
                          rerank_candidates=4, final_k=3)
    return Retriever(cfg, store, chunks)


def test_sources_none_keeps_every_document():
    for mode in ("vector", "bm25", "hybrid"):
        found = {c.metadata["source"] for c in _retriever(mode).rank("staj defteri teslim", depth=4)}
        assert "b.pdf" in found, mode


def test_sources_filter_excludes_other_documents_in_every_mode():
    for mode in ("vector", "bm25", "hybrid"):
        r = _retriever(mode)
        ranked = r.rank("staj defteri teslim", depth=4, sources={"a.pdf", "c.pdf"})
        assert ranked and {c.metadata["source"] for c in ranked} <= {"a.pdf", "c.pdf"}, mode
        assert {c.metadata["source"] for c in r.search("staj defteri teslim", sources={"a.pdf"})} == {"a.pdf"}, mode
