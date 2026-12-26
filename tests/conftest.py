from pathlib import Path

import pytest

from rigroom import desk, report, shifts

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root():
    return ROOT


@pytest.fixture(scope="session")
def cfg():
    return report.config(ROOT)


@pytest.fixture(scope="session")
def rows():
    return shifts.load(ROOT / "data" / "shifts.csv.gz")


@pytest.fixture
def day():
    return desk.load(ROOT / "data" / "sample_day")
