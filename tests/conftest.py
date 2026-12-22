import pytest
from pathlib import Path
from datasleuth.demo_data import generate_demo_data

@pytest.fixture
def demo_dir(tmp_path: Path):
    generate_demo_data(tmp_path)
    return tmp_path
