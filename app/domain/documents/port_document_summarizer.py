from abc import ABC, abstractmethod


class DocumentSummarizer(ABC):
    @abstractmethod
    def summarize(self, text: str) -> str:
        ...
