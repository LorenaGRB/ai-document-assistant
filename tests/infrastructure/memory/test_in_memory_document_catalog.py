from datetime import datetime

from app.domain.documents.entity_document import Document
from app.domain.documents.port_document_repository import DocumentRepository
from app.infrastructure.memory.in_memory_document_catalog import InMemoryDocumentCatalog


def make_doc(filename: str, status: str) -> Document:
    return Document(id=filename, filename=filename, storage_path=f"path/{filename}", status=status, created_at=datetime(2026, 1, 1))


class FakeRepository(DocumentRepository):
    def __init__(self, documents):
        self.documents = list(documents)
        self.list_all_calls = 0

    def list_all(self):
        self.list_all_calls += 1
        return list(self.documents)

    def exists_by_filename(self, filename):
        raise NotImplementedError

    def save(self, filename, storage_path):
        raise NotImplementedError

    def update_status(self, document_id, status):
        raise NotImplementedError


def test_first_get_queries_once_and_returns_only_processed():
    repo = FakeRepository([make_doc("a.pdf", "processed"), make_doc("b.pdf", "processing"), make_doc("c.pdf", "failed")])
    catalog = InMemoryDocumentCatalog(repo)

    assert catalog.get() == ["a.pdf"]
    assert repo.list_all_calls == 1


def test_second_get_does_not_query_again():
    repo = FakeRepository([make_doc("a.pdf", "processed")])
    catalog = InMemoryDocumentCatalog(repo)

    catalog.get()
    catalog.get()

    assert repo.list_all_calls == 1


def test_empty_result_is_cached_as_loaded():
    repo = FakeRepository([])
    catalog = InMemoryDocumentCatalog(repo)

    assert catalog.get() == []
    assert catalog.get() == []
    assert repo.list_all_calls == 1


def test_clear_forces_reload_and_sees_new_document():
    repo = FakeRepository([make_doc("a.pdf", "processed")])
    catalog = InMemoryDocumentCatalog(repo)
    assert catalog.get() == ["a.pdf"]

    repo.documents.append(make_doc("new.pdf", "processed"))
    catalog.clear()

    assert catalog.get() == ["a.pdf", "new.pdf"]
    assert repo.list_all_calls == 2
