from app.application.service_process_document import ProcessDocumentService


class FakeExtractor:
    def __init__(self, calls, fail=False):
        self.calls, self.fail = calls, fail

    def extract(self, file_bytes):
        self.calls.append(("extract",))
        if self.fail:
            raise RuntimeError("boom")
        return "some text to chunk"


class FakeEmbedding:
    def __init__(self, calls):
        self.calls = calls

    def embed(self, text):
        self.calls.append(("embed",))
        return [0.1, 0.2]


class FakeVectorStore:
    def __init__(self, calls):
        self.calls = calls

    def add(self, chunks):
        self.calls.append(("vector_add", len(chunks)))


class FakeRepository:
    def __init__(self, calls, summary_error=False):
        self.calls = calls
        self.summary_error = summary_error

    def update_summary(self, document_id, summary):
        self.calls.append(("update_summary", summary))
        if self.summary_error:
            raise RuntimeError("db down")

    def update_status(self, document_id, status):
        self.calls.append(("update_status", status))


class FakeNotifier:
    def __init__(self, calls):
        self.calls = calls

    def notify(self, document_id, status):
        self.calls.append(("notify", status))


class FakeSummarizer:
    def __init__(self, calls, fail=False):
        self.calls, self.fail = calls, fail

    def summarize(self, text):
        self.calls.append(("summarize",))
        if self.fail:
            raise RuntimeError("llm down")
        return "a summary"


class FakeCatalog:
    def __init__(self, calls):
        self.calls = calls

    def clear(self):
        self.calls.append(("catalog.clear",))


def build(fail=False, summarizer_fails=False, summary_save_fails=False):
    calls = []
    service = ProcessDocumentService(
        extractor=FakeExtractor(calls, fail),
        embedding=FakeEmbedding(calls),
        vector_store=FakeVectorStore(calls),
        repository=FakeRepository(calls, summary_save_fails),
        notifier=FakeNotifier(calls),
        document_catalog=FakeCatalog(calls),
        summarizer=FakeSummarizer(calls, summarizer_fails),
    )
    return service, calls


def test_success_orders_status_then_catalog_clear_then_notify():
    service, calls = build()

    service.execute(b"data", "doc-1", "a.pdf")

    names = [c for c in calls if c[0] != "embed"]
    assert names == [
        ("extract",),
        ("vector_add", 1),
        ("summarize",),
        ("update_summary", "a summary"),
        ("update_status", "processed"),
        ("catalog.clear",),
        ("notify", "processed"),
    ]
    assert ("update_status", "failed") not in calls


def test_failure_marks_failed_notifies_and_does_not_clear_catalog():
    service, calls = build(fail=True)

    service.execute(b"data", "doc-1", "a.pdf")

    assert ("update_status", "failed") in calls
    assert ("notify", "failed") in calls
    assert ("catalog.clear",) not in calls
    assert ("update_status", "processed") not in calls


def test_summarizer_failure_does_not_fail_document():
    service, calls = build(summarizer_fails=True)

    service.execute(b"data", "doc-1", "a.pdf")

    assert ("update_summary", "a summary") not in calls
    assert ("update_status", "processed") in calls
    assert ("update_status", "failed") not in calls
    assert ("notify", "processed") in calls


def test_update_summary_failure_does_not_fail_document():
    service, calls = build(summary_save_fails=True)

    service.execute(b"data", "doc-1", "a.pdf")

    assert ("update_status", "processed") in calls
    assert ("update_status", "failed") not in calls
    assert ("catalog.clear",) in calls


def test_extractor_failure_skips_summary():
    service, calls = build(fail=True)

    service.execute(b"data", "doc-1", "a.pdf")

    assert ("summarize",) not in calls
    assert ("update_status", "failed") in calls
