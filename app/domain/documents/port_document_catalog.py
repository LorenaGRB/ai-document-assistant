from abc import ABC, abstractmethod

from app.domain.documents.entity_catalog_entry import CatalogEntry

class DocumentCatalog(ABC):
    @abstractmethod
    def get(self) -> list[CatalogEntry]:
        ...

    @abstractmethod
    def clear(self)-> None:
        ...
