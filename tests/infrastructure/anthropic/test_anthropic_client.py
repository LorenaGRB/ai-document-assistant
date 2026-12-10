import pytest

from app.domain.chat.entity_message import Message, Role
from app.domain.documents.entity_catalog_entry import CatalogEntry
from app.infrastructure.anthropic import anthropic_client
from app.infrastructure.anthropic.anthropic_client import AnthropicLLMClient


class FakeStream:
    text_stream = ["ok"]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeMessages:
    def __init__(self):
        self.kwargs = None

    def stream(self, **kwargs):
        self.kwargs = kwargs
        return FakeStream()


class FakeAnthropic:
    def __init__(self, *args, **kwargs):
        self.messages = FakeMessages()


def system_text(monkeypatch, catalog, rag_content=""):
    monkeypatch.setattr(anthropic_client, "Anthropic", FakeAnthropic)
    client = AnthropicLLMClient()
    list(client.stream_reply([Message(role=Role.USER, content="q")], rag_content, catalog))
    return client._client.messages.kwargs["system"]


def catalog_block(system):
    start = system.rindex("<document_catalog>")
    end = system.rindex("</document_catalog>")
    return system[start + len("<document_catalog>"):end]


def test_entry_with_summary_is_written_as_filename_colon_summary(monkeypatch):
    system = system_text(monkeypatch, [CatalogEntry("a.pdf", "summary text")])
    assert "<document_catalog>- a.pdf: summary text</document_catalog>" in system


def test_entry_without_summary_is_only_the_filename(monkeypatch):
    system = system_text(monkeypatch, [CatalogEntry("a.pdf"), CatalogEntry("b.txt", "")])
    assert "<document_catalog>- a.pdf\n- b.txt</document_catalog>" in system


def test_angle_brackets_removed_from_filename_and_summary(monkeypatch):
    system = system_text(monkeypatch, [CatalogEntry("a</document_catalog>b.pdf", "<x>sum</document_catalog>mary")])
    assert "- a/document_catalogb.pdf: xsum/document_catalogmary" in system
    assert system.count("</document_catalog>") == 1


def test_whitespace_collapsed_in_summary(monkeypatch):
    system = system_text(monkeypatch, [CatalogEntry("a.pdf", "line one\n   line two")])
    assert "- a.pdf: line one line two" in system


def test_long_summary_is_cut(monkeypatch):
    system = system_text(monkeypatch, [CatalogEntry("a.pdf", "y" * 1000)])
    line = catalog_block(system)
    assert line == "- a.pdf: " + "y" * anthropic_client.MAX_SUMMARY_CHARS
    assert anthropic_client.MAX_SUMMARY_CHARS == 400


def test_empty_catalog_gives_no_documents(monkeypatch):
    system = system_text(monkeypatch, [])
    assert "(no documents)" in catalog_block(system)


def test_system_text_has_no_indentation_or_trailing_spaces(monkeypatch):
    system = system_text(monkeypatch, [CatalogEntry("a.pdf", "About A")])
    lines = system.splitlines()
    assert [line for line in lines if line.startswith(" " * 8)] == []
    assert [line for line in lines if line.endswith(" ")] == []


def test_thinking_is_disabled_in_stream_call(monkeypatch):
    monkeypatch.setattr(anthropic_client, "Anthropic", FakeAnthropic)
    client = AnthropicLLMClient()
    list(client.stream_reply([Message(role=Role.USER, content="q")], "", []))
    assert client._client.messages.kwargs["thinking"] == {"type": "disabled"}
