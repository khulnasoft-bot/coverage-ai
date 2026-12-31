from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from coveragent.main_full_repo import run


class MockContextHelper:
    def __init__(self, args):
        self.args = args

    @asynccontextmanager
    async def start_server(self):
        yield object()

    async def find_test_file_context(self, test_file):
        return ["src/example.py"]

    async def analyze_context(self, test_file, context_files, ai_caller):
        return "src/example.py", ["src/example.py"]


@pytest.mark.asyncio
async def test_run_reports_progress_and_summary(mocker):
    args = SimpleNamespace(
        project_language="python",
        project_root="/tmp/project",
        suppress_log_files=True,
        api_base="",
        model="test-model",
    )

    mocker.patch(
        "coveragent.main_full_repo.get_settings",
        return_value={"default": MagicMock()},
    )
    mocker.patch(
        "coveragent.main_full_repo.extract_settings_file_arg",
        return_value=None,
    )
    mocker.patch(
        "coveragent.main_full_repo.parse_args_full_repo",
        return_value=args,
    )
    mocker.patch(
        "coveragent.main_full_repo.find_test_files",
        return_value=["tests/test_example.py"],
    )
    mocker.patch(
        "coveragent.main_full_repo.ContextHelper",
        side_effect=MockContextHelper,
    )
    mocker.patch(
        "coveragent.main_full_repo.AICaller",
        return_value=MagicMock(),
    )
    mocker.patch(
        "coveragent.main_full_repo.CoverAgentConfig.from_cli_args_with_defaults",
        return_value=MagicMock(),
    )
    mock_agent = MagicMock()
    mocker.patch(
        "coveragent.main_full_repo.CoverAgent",
        return_value=mock_agent,
    )
    console = mocker.patch("coveragent.main_full_repo.cli_ui.console")

    await run()

    printed = "\n".join(str(call.args[0]) for call in console.print.call_args_list)
    assert "Progress:" in printed
    assert "1/1" in printed
    assert "Full-repository summary" in printed
    assert "Extended: 1" in printed
    mock_agent.run.assert_called_once()


@pytest.mark.asyncio
async def test_run_with_no_test_files_stops_before_language_server(mocker):
    args = SimpleNamespace(project_language="python")

    mocker.patch(
        "coveragent.main_full_repo.get_settings",
        return_value={"default": MagicMock()},
    )
    mocker.patch(
        "coveragent.main_full_repo.extract_settings_file_arg",
        return_value=None,
    )
    mocker.patch(
        "coveragent.main_full_repo.parse_args_full_repo",
        return_value=args,
    )
    mocker.patch(
        "coveragent.main_full_repo.find_test_files",
        return_value=[],
    )
    context_helper = mocker.patch("coveragent.main_full_repo.ContextHelper")
    console = mocker.patch("coveragent.main_full_repo.cli_ui.console")

    await run()

    printed = "\n".join(str(call.args[0]) for call in console.print.call_args_list)
    assert "No test files found" in printed
    context_helper.assert_called_once_with(args)
