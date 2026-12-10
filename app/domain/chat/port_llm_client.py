from abc import ABC, abstractmethod
from typing import Iterator

from app.domain.chat.entity_message import Message
from app.domain.documents.entity_catalog_entry import CatalogEntry


class LLMClient(ABC):
    @abstractmethod
    def stream_reply(self, messages: list[Message], rag_content: str, catalog: list[CatalogEntry]) -> Iterator[str]:
        ...
