import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from lms_insight.llm import stream_llm_explanation


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = MagicMock()
    client.__enter__.return_value = client
    stream = client.responses.create.return_value
    stream.__enter__.return_value = stream
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=Mock(return_value=client)))
    return client, stream


def text_event(text):
    return SimpleNamespace(type="response.output_text.delta", delta=text)


def test_yields_text_before_completion_and_closes_resources(provider):
    client, stream = provider
    stream.__iter__.return_value = iter([
        SimpleNamespace(type="response.created"),
        text_event("Verified "),
        text_event("facts."),
        SimpleNamespace(type="response.completed"),
    ])

    fragments = stream_llm_explanation("stu-1001", "sec-101", {})

    assert next(fragments) == "Verified "
    stream.__exit__.assert_not_called()
    assert next(fragments) == "facts."
    assert list(fragments) == []
    assert client.responses.create.call_args.kwargs["stream"] is True
    stream.__exit__.assert_called_once()
    client.__exit__.assert_called_once()


@pytest.mark.parametrize("event_type", ["response.failed", "response.incomplete", "error"])
def test_provider_failure_marks_partial_text_without_exposing_error_details(provider, event_type):
    client, stream = provider
    stream.__iter__.return_value = iter([
        text_event("Partial explanation."),
        SimpleNamespace(type=event_type, message="private provider details"),
    ])

    text = "".join(stream_llm_explanation("stu-1001", "sec-101", {}))

    assert text.startswith("Partial explanation.")
    assert "explanation incomplete" in text
    assert "evidence report remains valid" in text
    assert "private provider details" not in text
    stream.__exit__.assert_called_once()
    client.__exit__.assert_called_once()


@pytest.mark.parametrize("partial_text", ["", "Partial explanation."])
def test_network_error_preserves_text_and_closes_resources(provider, partial_text):
    client, stream = provider

    def interrupted_events():
        if partial_text:
            yield text_event(partial_text)
        raise TimeoutError("private connection details")

    stream.__iter__.side_effect = interrupted_events

    text = "".join(stream_llm_explanation("stu-1001", "sec-101", {}))

    assert text.startswith(partial_text)
    assert "TimeoutError" in text
    assert "incomplete" in text
    assert "private connection details" not in text
    stream.__exit__.assert_called_once()
    client.__exit__.assert_called_once()


def test_stream_ending_without_completion_is_not_reported_as_success(provider):
    _, stream = provider
    stream.__iter__.return_value = iter([text_event("Partial explanation.")])

    text = "".join(stream_llm_explanation("stu-1001", "sec-101", {}))

    assert text.startswith("Partial explanation.")
    assert "stream ended before completion" in text


def test_empty_response_has_fallback(provider):
    _, stream = provider
    stream.__iter__.return_value = iter([SimpleNamespace(type="response.completed")])

    text = "".join(stream_llm_explanation("stu-1001", "sec-101", {}))

    assert "LLM returned no text" in text


def test_refusal_is_shown(provider):
    _, stream = provider
    stream.__iter__.return_value = iter([
        SimpleNamespace(type="response.refusal.delta", delta="Cannot explain this request."),
        SimpleNamespace(type="response.completed"),
    ])

    assert list(stream_llm_explanation("stu-1001", "sec-101", {})) == ["Cannot explain this request."]


def test_closing_consumer_releases_stream_and_client(provider):
    client, stream = provider
    stream.__iter__.return_value = iter([text_event("Partial explanation.")])
    fragments = stream_llm_explanation("stu-1001", "sec-101", {})
    next(fragments)

    fragments.close()

    stream.__exit__.assert_called_once()
    client.__exit__.assert_called_once()


def test_missing_key_does_not_call_provider(provider, monkeypatch):
    client, _ = provider
    monkeypatch.delenv("OPENAI_API_KEY")

    text = "".join(stream_llm_explanation("stu-1001", "sec-101", {}))

    assert "LLM mode is off" in text
    client.responses.create.assert_not_called()


def test_missing_sdk_reports_install_command(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setitem(sys.modules, "openai", None)

    text = "".join(stream_llm_explanation("stu-1001", "sec-101", {}))

    assert "uv run --extra llm" in text
