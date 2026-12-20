from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import BinaryIO

import pandas as pd
from werkzeug.utils import secure_filename

_DATASET_ID_PATTERN = re.compile(r"^[a-f0-9]{12}$")


class StorageError(ValueError):
    """Raised when an uploaded file or dataset lookup violates safety rules."""


def ensure_upload_dir(upload_dir: Path) -> Path:
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir.resolve()


def save_csv_upload(
    file_storage: BinaryIO | object,
    original_filename: str | None,
    upload_dir: Path,
    allowed_extensions: frozenset[str] = frozenset({".csv"}),
) -> tuple[str, str]:
    """Validate and persist an uploaded CSV under an opaque UUID-based filename.

    Returns a tuple of ``(dataset_id, display_name)``.
    """
    if not original_filename:
        raise StorageError("Please select a CSV file to upload.")

    cleaned_name = secure_filename(original_filename)
    if not cleaned_name:
        raise StorageError("The uploaded filename contains no valid characters.")

    suffix = Path(cleaned_name).suffix.lower()
    if suffix not in allowed_extensions:
        raise StorageError("Only .csv files are supported.")

    root = ensure_upload_dir(upload_dir)
    dataset_id = uuid.uuid4().hex[:12]
    target = (root / f"{dataset_id}.csv").resolve()

    if not target.is_relative_to(root):
        raise StorageError("Resolved upload path escapes the upload directory.")

    if hasattr(file_storage, "save"):
        file_storage.save(str(target))
    else:
        raise StorageError("Invalid upload stream.")

    # Verify the uploaded bytes parse cleanly as a non-empty CSV.
    try:
        sample_df = read_csv_safely(target, nrows=5)
    except Exception as exc:
        target.unlink(missing_ok=True)
        raise StorageError(f"Could not parse uploaded CSV file: {exc}") from exc

    if sample_df.shape[1] == 0:
        target.unlink(missing_ok=True)
        raise StorageError("Uploaded CSV does not contain any columns.")

    return dataset_id, cleaned_name


def resolve_upload_path(dataset_id: str, upload_dir: Path) -> Path:
    """Resolve an uploaded dataset ID safely inside ``upload_dir``."""
    if not _DATASET_ID_PATTERN.match(dataset_id):
        raise StorageError("Invalid dataset identifier.")

    root = ensure_upload_dir(upload_dir)
    candidate = (root / f"{dataset_id}.csv").resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file():
        raise StorageError("Dataset not found.")
    return candidate


def read_csv_safely(path: Path, nrows: int | None = None) -> pd.DataFrame:
    """Read a CSV trying UTF-8 (with BOM support) then Latin-1 fallback."""
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, nrows=nrows, low_memory=False)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise StorageError(f"Unable to decode CSV file: {last_error}")


def sanitize_cell_value(value: object) -> str:
    """Neutralize spreadsheet formula injection when exporting CSV values."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text
