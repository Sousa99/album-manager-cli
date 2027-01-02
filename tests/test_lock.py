from pathlib import Path

import pytest

from src.utils.lock_utils import RunLock


def test_run_lock_prevents_overlapping_runs(tmp_path: Path) -> None:
    lock_path = tmp_path / ".album-manager-cli.lock"

    with RunLock(lock_path), pytest.raises(RuntimeError, match="already running"):
        RunLock(lock_path).acquire()

    with RunLock(lock_path):
        pass
