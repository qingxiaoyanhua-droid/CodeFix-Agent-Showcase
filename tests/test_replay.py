from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch

import pytest

from demo import BUG, FIX, replay
from src.core.quality import check_ruff

REDUNDANT = "def add(a, b):\n    total = a + b\n    return a + b"


def test_retry_after_failure():
    result = replay()
    assert [r.execution_result.success for r in result.iterations] == [False, True]
    assert result.large_model_calls == 1
    assert result.fixed_code == FIX


def test_ruff_detects_unused_local():
    assert check_ruff(FIX) == []
    assert check_ruff(REDUNDANT)[0].startswith("F841 ")


@pytest.mark.parametrize("reply, expected", [(BUG, REDUNDANT), (FIX, FIX),
    (REDUNDANT.replace("total", "unused"), REDUNDANT)])
def test_accept_only_clean_working_rewrites(reply, expected):
    result = replay(REDUNDANT, reply)
    assert result.success and result.fixed_code == expected
    assert len(result.iterations) == 2


@pytest.mark.parametrize("status, output", [(2, ""), (1, "[]"), (0, "bad JSON")])
def test_bad_tool_output_is_unknown(status, output):
    with patch("src.core.quality.subprocess.run",
               return_value=CompletedProcess([], status, output, "error")):
        assert check_ruff(FIX) is None


@pytest.mark.parametrize("error", [FileNotFoundError(), TimeoutExpired("ruff", 10)])
def test_tool_unavailable(error):
    with patch("src.core.quality.subprocess.run", side_effect=error):
        assert check_ruff(FIX) is None
