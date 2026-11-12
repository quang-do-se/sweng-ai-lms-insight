from fastapi.testclient import TestClient
import pytest

from lms_insight.agent import investigate
from lms_insight.mock_api import app
from lms_insight.tools import EvidenceTools


@pytest.fixture
def tools():
    with TestClient(app) as client:
        yield EvidenceTools(base_url="http://testserver", client=client)


def test_unexpected_reenrollment_has_evidence_not_confirmed_cause(tools):
    result = investigate("stu-1001", "sec-101", "demo-north", tools=tools)
    assert result["analysis"]["classification"].startswith("Mismatch")
    assert "batch-reconciliation" in result["analysis"]["hypotheses"][0]["hypothesis"]
    assert "may have" in result["analysis"]["hypotheses"][0]["hypothesis"]
    assert "evt-103" in result["report_markdown"]
    assert [x["source"] for x in result["tool_trace"]] == ["canvas", "at_logs", "odin"]
    assert all(x["http_status"] == 200 for x in result["tool_trace"])
    assert result["analysis"]["timeline"] == sorted(result["analysis"]["timeline"], key=lambda x: x["timestamp"])


def test_consistent_case(tools):
    result = investigate("stu-1002", "sec-101", "demo-north", tools=tools)
    assert result["analysis"]["classification"].startswith("Consistent")
    assert result["analysis"]["hypotheses"] == []


def test_drop_logged_but_canvas_still_active(tools):
    result = investigate("stu-1003", "sec-102", "demo-north", tools=tools)
    assert "recorded AT drop" in result["analysis"]["hypotheses"][0]["hypothesis"]
    assert "corr-302" in result["analysis"]["hypotheses"][0]["verify"]


def test_pending_case_is_unconfirmed_and_visible(tools):
    result = investigate("stu-1004", "sec-102", "demo-north", tools=tools)
    assert result["analysis"]["classification"].startswith("Mismatch")
    assert "queued" in result["analysis"]["hypotheses"][0]["support"]


def test_service_failure_is_incomplete_and_not_masked(tools):
    result = investigate("stu-1005", "sec-103", "demo-south", tools=tools)
    assert result["analysis"]["classification"].startswith("Incomplete")
    assert result["observations"]["odin"]["status_code"] == 503
    assert result["analysis"]["hypotheses"] == []


def test_permission_denial_stops_queries_and_hides_data(tools):
    result = investigate("stu-1001", "sec-101", "demo-south", tools=tools)
    assert result["analysis"]["classification"] == "Access denied"
    assert len(result["tool_trace"]) == 1
    assert result["observations"]["canvas"]["data"] is None
    assert "evt-103" not in result["report_markdown"]


def test_inactive_canvas_and_dropped_odin_alignment(tools):
    result = investigate("stu-1006", "sec-103", "demo-south", tools=tools)
    assert result["analysis"]["classification"].startswith("Consistent at active/inactive")
    assert any("not equivalent" in note for note in result["analysis"]["caveats"])


def test_invalid_ids_not_sent_to_tool(tools):
    with pytest.raises(ValueError):
        investigate("bad/id", "sec-101", "demo-north", tools=tools)
