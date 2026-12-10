from app.domain.documents.port_document_catalog import DocumentCatalog
from app.domain.documents.port_document_extractor import DocumentExtractor
from app.domain.documents.port_document_notifier import DocumentNotifier
from app.domain.documents.port_document_repository import DocumentRepository
from app.domain.documents.port_document_summarizer import DocumentSummarizer
from app.domain.rag.port_embedding import Embedding
from app.domain.rag.port_vector_store import VectorStore
from app.domain.rag.entity_chunk import Chunk
from app.domain.rag.service_chunking import chunk
import logging

logger = logging.getLogger(__name__)

class ProcessDocumentService:
    def __init__(self, extractor: DocumentExtractor, embedding: Embedding, vector_store: VectorStore, repository: DocumentRepository,
                 notifier: DocumentNotifier, document_catalog: DocumentCatalog, summarizer: DocumentSummarizer):
        self._extractor = extractor
        self._embedding = embedding
        self._vector_store = vector_store
        self._repository = repository
        self._notifier = notifier
        self._document_catalog = document_catalog
        self._summarizer = summarizer

    def execute(self, file_bytes: bytes, document_id: str, document_filename: str) -> None:
        try:
            text = self._extractor.extract(file_bytes)
            chunked_list = chunk(text, chunk_size=2000, overlap=200)

            chunks = [
                Chunk(
                    text=chunked_text,
                    vector=self._embedding.embed(chunked_text),
                    document_id=document_id,
                    chunk_index=index,
                    document_filename=document_filename
                )
                for index, chunked_text in enumerate(chunked_list)
            ]

            self._vector_store.add(chunks)
            self._save_summary(document_id, text)
            self._repository.update_status(document_id, "processed")
            self._document_catalog.clear()
            self._notifier.notify(document_id, "processed")
        except Exception as e:
            logger.exception("Failed to process document %s", document_id)
            self._repository.update_status(document_id, "failed")
            self._notifier.notify(document_id, "failed")

    def _save_summary(self, document_id: str, text: str) -> None:
        # A summary failure must never make the document "failed".
        try:
            summary = self._summarizer.summarize(text)
            if summary:
                self._repository.update_summary(document_id, summary)
        except Exception:
            logger.exception("Could not summarize document %s", document_id)
