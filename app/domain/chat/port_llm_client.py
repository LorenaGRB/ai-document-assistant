from abc import ABC, abstractmethod
from typing import Iterator

from app.domain.chat.entity_message import Message
from app.domain.documents.port_document_catalog import DocumentCatalog


class LLMClient(ABC):
    @abstractmethod
    def stream_reply(self, messages: list[Message], rag_content: str, catalog:list[str]) -> Iterator[str]:
        ...
