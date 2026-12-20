from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from data_explorer.storage import StorageError


@dataclass(frozen=True)
class SampleDataset:
    slug: str
    title: str
    domain: str
    description: str
    filename: str


SAMPLES: tuple[SampleDataset, ...] = (
    SampleDataset(
        slug="retail-operations",
        title="Retail Sales Operations",
        domain="Consumer & Retail",
        description=(
            "Multi-region transactional sales ledger with revenue, units, discount tiers, "
            "channel mix, fulfillment SLA, and intentional missingness for quality auditing."
        ),
        filename="retail_operations.csv",
    ),
    SampleDataset(
        slug="clinic-opd",
        title="Clinic OPD Throughput",
        domain="Healthcare Operations",
        description=(
            "Outpatient visit logs across departments capturing wait times, triage priority, "
            "consultation duration, billing charges, and follow-up flags."
        ),
        filename="clinic_opd_metrics.csv",
    ),
)

SAMPLE_INDEX: dict[str, SampleDataset] = {sample.slug: sample for sample in SAMPLES}


def list_samples() -> list[SampleDataset]:
    return list(SAMPLES)


def resolve_sample_path(slug: str, sample_dir: Path) -> tuple[SampleDataset, Path]:
    sample = SAMPLE_INDEX.get(slug)
    if sample is None:
        raise StorageError("Unknown sample dataset.")

    root = sample_dir.resolve()
    target = (root / sample.filename).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise StorageError(f"Sample dataset file is missing: {sample.filename}")
    return sample, target
