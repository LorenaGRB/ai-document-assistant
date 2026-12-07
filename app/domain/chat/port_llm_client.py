from abc import ABC, abstractmethod
from typing import Iterator

from app.domain.chat.entity_message import Message


class LLMClient(ABC):
    @abstractmethod
    def stream_reply(self, messages: list[Message], rag_content: str, catalog: list[str]) -> Iterator[str]:
        ...
