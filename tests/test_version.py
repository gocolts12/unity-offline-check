import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _expected_version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


@pytest.mark.parametrize("flag", ["--version", "version"])
def test_bash_cli_reports_version(flag: str) -> None:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash not available")
    proc = subprocess.run(
        [bash, str(ROOT / "unity-offline-check"), flag],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == _expected_version()


@pytest.mark.parametrize("flag", ["--version", "version"])
def test_powershell_cli_reports_version(flag: str) -> None:
    ps = shutil.which("pwsh") or (shutil.which("powershell") if sys.platform == "win32" else None)
    if ps is None:
        pytest.skip("PowerShell not available")
    proc = subprocess.run(
        [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "unity-offline-check.ps1"), flag],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == _expected_version()
