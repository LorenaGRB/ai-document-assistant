from functools import lru_cache

from app.domain.documents.port_document_catalog import DocumentCatalog
from app.infrastructure.memory.in_memory_document_catalog import InMemoryDocumentCatalog
from app.infrastructure.supabase.supabase_document_repository import SupabaseDocumentRepository


@lru_cache
def get_document_catalog() -> DocumentCatalog:
    return InMemoryDocumentCatalog(SupabaseDocumentRepository())
