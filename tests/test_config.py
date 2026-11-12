import json
import os
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from lms_insight import config
from lms_insight.llm import optional_llm_explanation


@pytest.fixture
def env_file(monkeypatch, tmp_path):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
    for name in ("OPENAI_API_KEY", "OPENAI_MODEL", "LMS_API_URL", "PYTHON_DOTENV_DISABLED"):
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / ".env"
    monkeypatch.setattr(config, "ENV_FILE", path)
    return path


def test_loads_project_settings_from_another_working_directory(env_file, monkeypatch, tmp_path):
    env_file.write_text(
        'OPENAI_API_KEY="test-file-key"\n'
        "OPENAI_MODEL=test-model\n"
        "LMS_API_URL=http://localhost:9001\n"
    )
    other_directory = tmp_path / "other"
    other_directory.mkdir()
    (other_directory / ".env").write_text("OPENAI_API_KEY=wrong-key\n")
    monkeypatch.chdir(other_directory)

    config.load_environment()

    assert os.environ["OPENAI_API_KEY"] == "test-file-key"
    assert os.environ["OPENAI_MODEL"] == "test-model"
    assert os.environ["LMS_API_URL"] == "http://localhost:9001"


def test_exported_environment_takes_precedence(env_file, monkeypatch):
    env_file.write_text("OPENAI_API_KEY=test-file-key\n")
    monkeypatch.setenv("OPENAI_API_KEY", "test-exported-key")

    config.load_environment()

    assert os.environ["OPENAI_API_KEY"] == "test-exported-key"


def test_missing_env_file_keeps_llm_optional(env_file):
    config.load_environment()

    assert "OPENAI_API_KEY" not in os.environ
    assert "LLM mode is off" in optional_llm_explanation("stu-1001", "sec-101", {})


@pytest.mark.parametrize("entrypoint", ["demo", "ui", "cli"])
def test_entrypoints_load_env_before_investigation(entrypoint, env_file, monkeypatch):
    import run_demo
    from lms_insight import cli, ui

    env_file.write_text("OPENAI_API_KEY=test-file-key\nLMS_API_URL=http://localhost:9001\n")

    def check_environment(*args, **kwargs):
        assert os.environ["OPENAI_API_KEY"] == "test-file-key"
        assert os.environ["LMS_API_URL"] == "http://localhost:9001"
        return {"report_markdown": "Report", "tool_trace": [], "ai_explanation": "Narrative"}

    if entrypoint == "demo":
        monkeypatch.setattr(run_demo, "start_mock_api", check_environment)
        monkeypatch.setattr(ui, "build_ui", Mock())
        run_demo.main()
    elif entrypoint == "ui":
        ui.build_ui()
    else:
        monkeypatch.setattr(sys, "argv", ["lms_insight.cli", "--llm"])
        monkeypatch.setattr(cli, "investigate", check_environment)
        cli.main()

    check_environment()


def test_env_key_enables_narrative_with_configured_model(env_file, monkeypatch):
    env_file.write_text("OPENAI_API_KEY=test-file-key\nOPENAI_MODEL=test-model\n")
    client = MagicMock()
    client.__enter__.return_value = client
    client.responses.create.return_value.__enter__.return_value = iter([
        SimpleNamespace(type="response.output_text.delta", delta="Test narrative."),
        SimpleNamespace(type="response.completed"),
    ])
    openai_constructor = Mock(return_value=client)
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=openai_constructor))
    config.load_environment()

    result = optional_llm_explanation("stu-1001", "sec-101", {"classification": "Consistent"})

    assert result == "Test narrative."
    openai_constructor.assert_called_once()
    request = client.responses.create.call_args.kwargs
    assert request["model"] == "test-model"
    assert json.loads(request["input"])["deterministic_analysis"] == {"classification": "Consistent"}
