import logging
from typing import List

from app.domain.rag.port_embedding import Embedding
from app.domain.rag.port_vector_store import VectorStore
from app.domain.rag.entity_retrieved_chunk import RetrievedChunk

logger = logging.getLogger(__name__)


class RetrievalService:
    def __init__(self, embedding: Embedding, vector_store: VectorStore, min_score: float = 0.2, top_k: int = 8):
        self._embedding = embedding
        self._vector_store = vector_store
        self._min_score = min_score
        self._top_k = top_k

    def retrieve(self, question: str) -> List[RetrievedChunk]:
        query_vector = self._embedding.embed(question)
        matches = self._vector_store.search(query_vector, self._top_k)
        logger.info(
            "Retrieval for %r (min_score=%s): %s",
            question,
            self._min_score,
            [(m.document_filename, m.chunk_index, round(m.score, 3)) for m in matches],
        )
        return [
            match for match in matches 
            if match.score >= self._min_score
        ]