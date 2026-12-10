import pytest

from app.infrastructure.anthropic import anthropic_document_summarizer as module
from app.infrastructure.anthropic.anthropic_document_summarizer import (
    MAX_INPUT_CHARS,
    SUMMARY_PROMPT,
    AnthropicDocumentSummarizer,
)


class FakeContent:
    type = "text"
    text = "  the summary \n"


class FakeResponse:
    def __init__(self, content=None):
        self.content = content if content is not None else [FakeContent()]


class FakeMessages:
    def __init__(self, content=None):
        self.kwargs = None
        self.content = content

    def create(self, **kwargs):
        self.kwargs = kwargs
        return FakeResponse(self.content)


class FakeAnthropic:
    content = None

    def __init__(self, *args, **kwargs):
        self.messages = FakeMessages(self.content)


class Block:
    def __init__(self, type, **attrs):
        self.type = type
        for key, value in attrs.items():
            setattr(self, key, value)


def summarize(monkeypatch, text):
    monkeypatch.setattr(module, "Anthropic", FakeAnthropic)
    summarizer = AnthropicDocumentSummarizer()
    result = summarizer.summarize(text)
    return result, summarizer._client.messages.kwargs


def test_text_is_whitespace_collapsed_and_wrapped(monkeypatch):
    _, kwargs = summarize(monkeypatch, "hello\n\n  world \t again")
    assert kwargs["messages"] == [{"role": "user", "content": "<document>hello world again</document>"}]
    assert kwargs["system"] == SUMMARY_PROMPT


def test_text_is_cut_to_max_input_chars(monkeypatch):
    _, kwargs = summarize(monkeypatch, "x" * (MAX_INPUT_CHARS + 500))
    assert kwargs["messages"][0]["content"] == "<document>" + "x" * MAX_INPUT_CHARS + "</document>"


def test_return_value_is_stripped(monkeypatch):
    result, _ = summarize(monkeypatch, "text")
    assert result == "the summary"


def test_summary_prompt_has_no_indentation():
    assert all(not line.startswith(" ") and not line.endswith(" ") for line in SUMMARY_PROMPT.splitlines())


def test_thinking_is_disabled(monkeypatch):
    _, kwargs = summarize(monkeypatch, "text")
    assert kwargs["thinking"] == {"type": "disabled"}


def test_only_text_blocks_are_read(monkeypatch):
    FakeAnthropic.content = [Block("thinking"), Block("text", text="  A summary.  ")]
    try:
        result, _ = summarize(monkeypatch, "text")
    finally:
        FakeAnthropic.content = None
    assert result == "A summary."


def test_no_text_block_raises_value_error(monkeypatch):
    FakeAnthropic.content = [Block("thinking")]
    try:
        with pytest.raises(ValueError, match="The model returned no text"):
            summarize(monkeypatch, "text")
    finally:
        FakeAnthropic.content = None
