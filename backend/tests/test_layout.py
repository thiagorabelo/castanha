"""Guards the test layout required by the plan (T003)."""

from pathlib import Path

TESTS_DIR = Path(__file__).parent


def test_test_directories_exist():
    for name in ("unit", "integration", "contract", "anonymity", "performance"):
        assert (TESTS_DIR / name).is_dir()
