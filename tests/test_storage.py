import io
from pathlib import Path

import pytest
from werkzeug.datastructures import FileStorage

from data_explorer.storage import (
    StorageError,
    resolve_upload_path,
    sanitize_cell_value,
    save_csv_upload,
)


def test_save_and_resolve_upload_uses_safe_uuid_name(tmp_path: Path):
    payload = b"region,sales\nWest,120\nNorth,90\n"
    storage = FileStorage(stream=io.BytesIO(payload), filename="../../evil name.csv")

    dataset_id, display_name = save_csv_upload(storage, storage.filename, tmp_path)
    assert len(dataset_id) == 12
    assert ".." not in display_name
    resolved = resolve_upload_path(dataset_id, tmp_path)
    assert resolved.parent == tmp_path.resolve()
    assert resolved.exists()


@pytest.mark.parametrize("bad_id", ["../secret", "abc123", "000000000000;rm", "GGGGGGGGGGGG"])
def test_resolve_upload_rejects_traversal_and_invalid_ids(tmp_path: Path, bad_id: str):
    with pytest.raises(StorageError):
        resolve_upload_path(bad_id, tmp_path)


def test_rejects_non_csv_extension(tmp_path: Path):
    storage = FileStorage(stream=io.BytesIO(b"hello"), filename="script.exe")
    with pytest.raises(StorageError):
        save_csv_upload(storage, storage.filename, tmp_path)


def test_sanitize_cell_value_prefixes_formulas():
    assert sanitize_cell_value("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert sanitize_cell_value("@cmd") == "'@cmd"
    assert sanitize_cell_value("normal") == "normal"
