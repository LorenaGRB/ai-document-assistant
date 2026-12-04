from app.domain.documents.port_document_catalog import DocumentCatalog
from app.domain.documents.port_document_repository import DocumentRepository

class InMemoryDocumentCatalog(DocumentCatalog):

    def __init__(self, repository: DocumentRepository):
        self._filenames: list[str] | None = None
        self._repository = repository

    def get(self) -> list[str]:
        if self._filenames is None:
            documents = self._repository.list_all()
            self._filenames = [document.filename for document in documents if document.status == "processed"]
        return self._filenames
        
    def clear(self) -> None:
        self._filenames = None