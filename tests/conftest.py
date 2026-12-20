import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from data_explorer import create_app  # noqa: E402
from data_explorer.config import AppConfig  # noqa: E402


@pytest.fixture()
def tmp_config(tmp_path: Path) -> AppConfig:
    sample_dir = Path(__file__).resolve().parents[1] / "sample_data"
    return AppConfig(
        upload_dir=tmp_path / "uploads",
        sample_dir=sample_dir,
        max_content_length=1024 * 1024,
        secret_key="test-secret-key",
        debug=False,
    )


@pytest.fixture()
def app(tmp_config: AppConfig):
    flask_app = create_app(tmp_config)
    flask_app.config["TESTING"] = True
    return flask_app


@pytest.fixture()
def client(app):
    return app.test_client()
