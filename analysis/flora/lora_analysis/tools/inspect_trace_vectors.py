#!/usr/bin/env python3
"""Quick utility to verify presence of trace_* vectors in a JSON export folder.

This is intentionally lightweight and tolerant to the two JSON shapes we have
seen in the exporter:

1) A plain list of vector dicts
2) A dict keyed by runId, whose value is a dict containing a "vectors" list
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


def _iter_vector_entries(obj: Any) -> Iterable[dict]:
    if isinstance(obj, list):
        for x in obj:
            if isinstance(x, dict):
                yield x
        return

    if isinstance(obj, dict):
        # Direct export: {"vectors": [...]} or the common wrapper {runId: {"vectors": [...]}}
        if isinstance(obj.get("vectors"), list):
            for x in obj["vectors"]:
                if isinstance(x, dict):
                    yield x
            return
        if len(obj) == 1:
            only_val = next(iter(obj.values()))
            if isinstance(only_val, dict) and isinstance(only_val.get("vectors"), list):
                for x in only_val["vectors"]:
                    if isinstance(x, dict):
                        yield x
                return


def load_trace_names_from_json(json_path: Path) -> set[str]:
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            obj = json.load(f)
    except Exception:
        return set()

    names: set[str] = set()
    for v in _iter_vector_entries(obj):
        n = v.get("name")
        if isinstance(n, str) and n.startswith("trace_"):
            names.add(n)
    return names


def categorize_file(path: Path) -> str:
    n = path.name
    if n.endswith("_trace_vectors.json"):
        return "trace_vectors"
    if n.endswith("_app_vectors.json"):
        return "app_vectors"
    return "other"


def main() -> int:
    ap = argparse.ArgumentParser(description="Inspect trace_* vectors in a JSON export folder")
    ap.add_argument("folder", help="Folder containing exported JSON files")
    args = ap.parse_args()

    folder = Path(args.folder)
    if not folder.exists() or not folder.is_dir():
        print(f"[ERROR] Folder not found: {folder}")
        return 2

    files = sorted(folder.glob("*.json"))
    print(f"Files scanned: {len(files)}")

    cat = Counter(categorize_file(f) for f in files)
    print("\nFile categories:")
    for k, v in cat.items():
        print(f"  {k:12s} {v}")

    counts = Counter()
    files_with_any = 0
    for f in files:
        names = load_trace_names_from_json(f)
        if names:
            files_with_any += 1
            counts.update(names)

    print(f"\nFiles containing ANY trace_* vectors: {files_with_any}/{len(files)}")
    if counts:
        print("\nTop trace vector names (by occurrences across files):")
        for name, c in counts.most_common(30):
            print(f"  {name:40s} {c}")
    else:
        print("\nNo trace_* vectors found in ANY scanned JSON file.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
