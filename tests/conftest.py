import pytest


@pytest.fixture(autouse=True)
def no_error_reports(monkeypatch):
    """Keep every test off GitHub, even in a shell with reporting configured."""
    monkeypatch.delenv("ERROR_REPORT_TOKEN", raising=False)
    monkeypatch.delenv("ERROR_REPORT_REPO", raising=False)

    def refuse(*args, **kwargs):
        raise AssertionError("A test tried to call GitHub")

    monkeypatch.setattr("app.reports._opener.open", refuse)
