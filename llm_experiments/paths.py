"""Locate moved experiment inputs without rewriting their recorded provenance."""
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _matches(path, expected):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected


def resolve_dataset(metadata, root=None):
    """Use the recorded dataset, or one unique local copy with identical hashes.

    An existing recorded directory remains authoritative: changed contents fail
    rather than silently selecting another dataset. Relocation is read-only.
    """
    root = Path(root) if root is not None else ROOT
    recorded = Path(metadata["directory"])
    if not recorded.is_absolute():
        recorded = root / recorded
    files = metadata["files_sha256"]
    if not files or not metadata.get("manifest_sha256"):
        raise ValueError("Dataset relocation requires manifest and data-file hashes.")
    for name in files:
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError(f"Unsafe dataset artifact path: {name}")

    def matches(directory):
        return (_matches(directory / "manifest.json", metadata["manifest_sha256"])
                and all(_matches(directory / name, expected) for name, expected in files.items()))

    if recorded.exists():
        if not matches(recorded):
            raise ValueError(f"Recorded dataset hash mismatch: {recorded}")
        return recorded.resolve()
    parent = root / "datasets"
    candidates = sorted({p.resolve() for p in parent.iterdir() if p.is_dir() and matches(p)}) if parent.is_dir() else []
    if len(candidates) != 1:
        raise ValueError(f"Cannot relocate dataset {metadata['directory']!r}: expected one hash-matching copy under {parent}, found {len(candidates)}.")
    return candidates[0]


def relocated_relative(recorded,root):
    manifest=Path(root)/'results/provenance/layout/repository-cleanup-manifest.json'
    if not manifest.exists():return recorded
    moves=json.loads(manifest.read_text())['moves'];seen=set()
    while True:
        if recorded in seen:raise ValueError('Relocation cycle.')
        seen.add(recorded);updated=recorded
        for old,new in sorted(moves,key=lambda x:len(x[0]),reverse=True):
            if Path(new).is_absolute() or '..' in Path(new).parts:raise ValueError('Unsafe relocation destination.')
            if recorded==old or recorded.startswith(old+'/'):updated=new+recorded[len(old):];break
        if updated==recorded:return recorded
        recorded=updated


def resolve_recorded_file(recorded, expected, root=None):
    """Resolve a historical inventory entry by repository suffix and SHA-256."""
    root = Path(root) if root is not None else ROOT
    recorded = Path(recorded)
    original = recorded if recorded.is_absolute() else root / recorded
    if original.exists():
        if not _matches(original, expected):
            raise ValueError(f"Historical artifact hash mismatch: {original}")
        return original.resolve()
    if not recorded.is_absolute():
        relocated=root/relocated_relative(recorded.as_posix(),root)
        if relocated.exists():
            if not _matches(relocated,expected):raise ValueError(f'Historical artifact hash mismatch: {relocated}')
            return relocated.resolve()
    # Prefer the longest matching suffix: archived source snapshots can contain
    # nested directories such as experiments/.../llm_experiments/.
    for index, part in enumerate(recorded.parts):
        if part in ("datasets", "experiments", "results", "mercury_artifacts", "scripts", "docs", "dataset_pipeline", "llm_experiments", "reference_solvers", "benchmark"):
            relative = Path(*recorded.parts[index:])
            if ".." not in relative.parts:
                candidate = root / relocated_relative(relative.as_posix(),root)
                if candidate.exists():
                    if not _matches(candidate, expected):
                        raise ValueError(f"Historical artifact hash mismatch: {candidate}")
                    return candidate.resolve()
    raise ValueError(f"Cannot relocate historical artifact with matching hash: {recorded}")


def run_directory(run_id, root=None):
    """Find a preserved run through layout aliases, or choose the raw archive inbox."""
    root=Path(root) if root is not None else ROOT
    if Path(run_id).name!=run_id or run_id in ('.','..'):raise ValueError('Unsafe run ID.')
    old='results/runs/'+run_id
    mapped=root/relocated_relative(old,root)
    if mapped.is_dir():return mapped
    archive=root/'results/archives/runs'/run_id
    if archive.is_dir():return archive
    # Selected runs are grouped by model; the alias map normally finds these.
    for file in (root/'results/runs').rglob('config.json') if (root/'results/runs').exists() else []:
        if any(p in file.parts for p in ('repair_revisions','retry_backup','retry_attempts','source_snapshot')):continue
        if json.loads(file.read_text()).get('run_id')==run_id:return file.parent
    return archive
