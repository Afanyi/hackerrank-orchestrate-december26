import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE_DIR))

from orchestrate.data import Dataset  # noqa: E402

DATASET_DIR = CODE_DIR.parent / "dataset"


@pytest.fixture(scope="session")
def ds() -> Dataset:
    return Dataset(DATASET_DIR)
