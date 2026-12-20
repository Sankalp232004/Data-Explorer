from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from data_explorer import create_app  # noqa: E402
from data_explorer.config import AppConfig  # noqa: E402

config = AppConfig.from_env()
app = create_app(config)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=config.debug)
