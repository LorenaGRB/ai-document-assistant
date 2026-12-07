from abc import ABC, abstractmethod

class DocumentCatalog(ABC):
    @abstractmethod
    def get(self) -> list[str]:
        ...

    @abstractmethod
    def clear(self)-> None:
        ...
