from datetime import datetime

import pytest

from app.application.service_chat import ChatService
from app.domain.chat.entity_message import Message, Role
from app.domain.documents.entity_catalog_entry import CatalogEntry
from app.domain.chat.entity_stored_message import MessageStatus, StoredMessage


class FakeCatalog:
    def __init__(self, names=None, error=None):
        self.names, self.error, self.get_calls = names or [], error, 0

    def get(self):
        self.get_calls += 1
        if self.error:
            raise self.error
        return self.names


class FakeLLM:
    def __init__(self):
        self.args = None

    def stream_reply(self, messages, rag_content, catalog):
        self.args = (messages, rag_content, catalog)
        yield "hel"
        yield "lo"


class FakeRetrieval:
    def retrieve(self, question):
        return []


class FakeMessageRepository:
    def __init__(self):
        self.status_updates = []
        self.completed = []

    def read_history_by_conversation_id(self, conversation_id):
        return []

    def save_question(self, question, conversation_id):
        return StoredMessage("m1", conversation_id, question, datetime(2026, 1, 1), MessageStatus.NEW)

    def update_status(self, message_id, status):
        self.status_updates.append((message_id, status))

    def complete_exchange(self, question, response):
        self.completed.append((question, response))


def build(catalog):
    llm, repo = FakeLLM(), FakeMessageRepository()
    return ChatService(catalog, llm, FakeRetrieval(), repo), llm, repo


def test_catalog_list_reaches_llm_as_third_argument():
    catalog = FakeCatalog([CatalogEntry("a.pdf", "About A"), CatalogEntry("b.pdf")])
    service, llm, repo = build(catalog)

    _, stream = service.send_message("hi")
    assert "".join(stream) == "hello"

    assert llm.args[2] == [CatalogEntry("a.pdf", "About A"), CatalogEntry("b.pdf")]


def test_catalog_failure_marks_question_failed_and_reraises():
    err = RuntimeError("catalog down")
    service, llm, repo = build(FakeCatalog(error=err))

    with pytest.raises(RuntimeError) as exc:
        service.send_message("hi")

    assert exc.value is err
    assert repo.status_updates == [("m1", MessageStatus.FAILED)]


def test_catalog_read_once_per_send_message():
    catalog = FakeCatalog([CatalogEntry("a.pdf")])
    service, llm, repo = build(catalog)

    _, stream = service.send_message("hi")
    list(stream)

    assert catalog.get_calls == 1
