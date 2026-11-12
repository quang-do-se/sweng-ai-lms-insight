from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from lms_insight.agent import investigate
from lms_insight.mock_api import app
from lms_insight.tools import EvidenceTools


@pytest.fixture
def ui(monkeypatch):
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
    from lms_insight import ui

    with TestClient(app) as client:
        result = investigate("stu-1001", "sec-101", tools=EvidenceTools("http://testserver", client=client))
    monkeypatch.setattr(ui, "investigate", Mock(return_value=result))
    return ui


def test_streaming_shows_evidence_before_requesting_narrative(ui, monkeypatch):
    narrative = Mock(return_value=iter(["Verified ", "facts."]))
    # Use a generator so the UI can close the stream when a request stops.
    def fragments(*args):
        yield from narrative(*args)

    monkeypatch.setattr(ui, "stream_llm_explanation", fragments)
    updates = ui.run_investigation("stu-1001", "sec-101", "demo-north", "Why?", True)

    initial = next(updates)

    assert "stu-1001" in initial[0]
    assert "Generating AI explanation" in initial[1]
    assert initial[2]["canvas"]["ok"]
    assert len(initial[5]) == 3
    narrative.assert_not_called()
    ui.investigate.assert_called_once_with("stu-1001", "sec-101", "demo-north", "Why?", use_llm=False)

    streamed = list(updates)

    assert [update[1] for update in streamed] == ["Verified ", "Verified facts."]
    assert all(update[index] == ui.gr.skip() for update in streamed for index in (0, 2, 3, 4, 5))
    narrative.assert_called_once()


def test_buffered_mode_shows_only_complete_explanation(ui, monkeypatch):
    narrative = Mock(return_value="Complete explanation.")
    monkeypatch.setattr(ui, "optional_llm_explanation", narrative)
    updates = ui.run_investigation("stu-1001", "sec-101", "demo-north", "Why?", True, False)

    next(updates)
    narrative.assert_not_called()
    remaining = list(updates)

    assert len(remaining) == 1
    assert remaining[0][1] == "Complete explanation."
    narrative.assert_called_once()


def test_disabled_llm_never_requests_narrative(ui, monkeypatch):
    streaming = Mock()
    buffered = Mock()
    monkeypatch.setattr(ui, "stream_llm_explanation", streaming)
    monkeypatch.setattr(ui, "optional_llm_explanation", buffered)

    updates = list(ui.run_investigation("stu-1001", "sec-101", "demo-north", "Why?", False))

    assert len(updates) == 1
    assert "not requested" in updates[0][1]
    streaming.assert_not_called()
    buffered.assert_not_called()


def test_closing_ui_update_stream_closes_narrative(ui, monkeypatch):
    closed = Mock()

    def fragments(*args):
        try:
            yield "Partial explanation."
        finally:
            closed()

    monkeypatch.setattr(ui, "stream_llm_explanation", fragments)
    updates = ui.run_investigation("stu-1001", "sec-101", "demo-north", "Why?", True)
    next(updates)
    next(updates)

    updates.close()

    closed.assert_called_once()


@pytest.mark.parametrize("error", [ValueError("Invalid ID"), RuntimeError("private details")])
def test_investigation_errors_are_returned_without_starting_llm(ui, monkeypatch, error):
    ui.investigate.side_effect = error
    narrative = Mock()
    monkeypatch.setattr(ui, "stream_llm_explanation", narrative)

    updates = list(ui.run_investigation("bad/id", "sec-101", "demo-north", "Why?", True))

    assert len(updates) == 1
    assert "Invalid input" in updates[0][0] or "could not complete" in updates[0][0]
    assert "private details" not in updates[0][0]
    assert updates[0][1:] == ("", {}, [], [], [])
    narrative.assert_not_called()
