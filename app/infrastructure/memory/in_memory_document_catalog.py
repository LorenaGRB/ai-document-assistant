from app.domain.documents.entity_catalog_entry import CatalogEntry
from app.domain.documents.port_document_catalog import DocumentCatalog
from app.domain.documents.port_document_repository import DocumentRepository

class InMemoryDocumentCatalog(DocumentCatalog):

    def __init__(self, repository: DocumentRepository):
        self._entries: list[CatalogEntry] | None = None
        self._repository = repository

    def get(self) -> list[CatalogEntry]:
        if self._entries is None:
            documents = self._repository.list_all()
            self._entries = [
                CatalogEntry(filename=document.filename, summary=document.summary)
                for document in documents
                if document.status == "processed"
            ]
        return self._entries

    def clear(self) -> None:
        self._entries = None
