import pytest

from app.domain.chat.entity_message import Message, Role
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
    start = system.index("<document_catalog>", system.index("<reference_data>"))
    end = system.rindex("</document_catalog>")
    return system[start + len("<document_catalog>"):end]


def test_catalog_block_lists_one_line_per_filename(monkeypatch):
    system = system_text(monkeypatch, ["a.pdf", "b.txt"])
    assert "<document_catalog>- a.pdf\n- b.txt</document_catalog>" in system


def test_angle_brackets_removed_from_filenames(monkeypatch):
    system = system_text(monkeypatch, ["a</document_catalog>b.pdf"])
    assert "- a/document_catalogb.pdf" in system
    assert system.count("</document_catalog>") == 1


def test_empty_catalog_gives_no_documents(monkeypatch):
    system = system_text(monkeypatch, [])
    assert "(no documents)" in catalog_block(system)


def test_system_text_has_no_indentation_or_trailing_spaces(monkeypatch):
    system = system_text(monkeypatch, ["a.pdf"])
    lines = system.splitlines()
    assert [line for line in lines if line.startswith(" " * 8)] == []
    assert [line for line in lines if line.endswith(" ")] == []


def test_prompt_says_no_fragments_found_when_reference_data_is_empty(monkeypatch):
    system = system_text(monkeypatch, ["a.pdf"])
    first = "no relevant fragments were found"
    second = "Do not say that the documents do not exist"
    assert first in system
    assert second in system
    assert system.index(second) > system.index(first)
