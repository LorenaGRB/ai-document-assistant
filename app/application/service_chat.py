import logging
import uuid
from typing import Iterator

from app.application.service_retrieval import RetrievalService
from app.domain.chat.entity_message import Message, Role
from app.domain.chat.entity_stored_message import MessageStatus, StoredMessage
from app.domain.chat.port_llm_client import LLMClient
from app.domain.chat.port_message_repository import MessageRepository
from app.domain.documents.entity_catalog_entry import CatalogEntry
from app.domain.documents.port_document_catalog import DocumentCatalog

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(
        self,
        document_catalog: DocumentCatalog,
        llm_client: LLMClient,
        retrieval_service: RetrievalService,
        message_repository: MessageRepository,
    ):
        self._document_catalog = document_catalog
        self._llm_client = llm_client
        self._retrieval_service = retrieval_service
        self._message_repository = message_repository

    def send_message(self, text: str, conversation_id: str | None = None) -> tuple[str, Iterator[str]]:
        # Not a generator: the preparation runs as soon as this method is called,
        # so the caller gets the conversation_id before the first chunk is streamed.
        conversation_id = conversation_id or str(uuid.uuid4())
        history = self._message_repository.read_history_by_conversation_id(conversation_id)
        question = Message(role=Role.USER, content=text)
        stored_question = self._message_repository.save_question(question, conversation_id)
        try:
            catalog = self._document_catalog.get()
            chunks = self._retrieval_service.retrieve(text)
            rag_content = "\n".join([f"[{chunk.document_filename}, chunk index {chunk.chunk_index}] {chunk.text}" for chunk in chunks])
            messages = [stored.message for stored in history] + [question]
        except Exception:
            self._mark_failed(stored_question)
            raise

        return conversation_id, self._stream_and_persist(messages, rag_content, stored_question, catalog)

    def _stream_and_persist(self, messages: list[Message], rag_content: str, stored_question: StoredMessage, catalog: list[CatalogEntry]) -> Iterator[str]:
        try:
            parts: list[str] = []
            for chunk in self._llm_client.stream_reply(messages, rag_content, catalog):
                parts.append(chunk)
                yield chunk
            self._message_repository.complete_exchange(
                stored_question, Message(role=Role.ASSISTANT, content="".join(parts))
            )
        except Exception:
            self._mark_failed(stored_question)
            raise
        # Only Exception is caught on purpose: a client disconnect raises GeneratorExit
        # (a BaseException), so the question stays as NEW. That is acceptable because
        # the history only reads COMPLETED messages.

    def _mark_failed(self, stored_question: StoredMessage) -> None:
        try:
            self._message_repository.update_status(stored_question.message_id, MessageStatus.FAILED)
        except Exception:
            # Never mask the original error: log this one and let the caller re-raise the original.
            logger.exception("Could not mark message %s as FAILED", stored_question.message_id)
