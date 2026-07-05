"""
segment.py  -  resolve which SEGMENT base resume a job/cluster tailors from.

Each cluster maps to a segment (config.filters.segments.map). A segment is its own
base resume at <dir>/<slug>.json with its own framing (locked facts are identical
across segments). Tech/analyst clusters -> python (tech) base; PM -> project-management;
client/BD -> business-development. Unmapped clusters fall back to `default`.

The base a job tailors from FOLLOWS the job's cluster (best-fit), with no forced BD/PM.

Usage:
  python segment.py --for "<Cluster Name>"     # print the segment base path (segments/<slug>.json)
  python segment.py --slug "<Cluster Name>"    # print just the segment slug
  python segment.py --list                     # print the full cluster -> base map
"""

import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"


def _cfg():
    seg = json.loads(CONFIG.read_text(encoding="utf-8"))["filters"].get("segments", {})
    return seg.get("dir", "segments"), seg.get("default", "python"), seg.get("map", {})


def slug_for(cluster):
    _, default, mapping = _cfg()
    return mapping.get(cluster, default)


def base_path_for(cluster):
    d, _, _ = _cfg()
    return f"{d}/{slug_for(cluster)}.json"


def main():
    if "--for" in sys.argv:
        print(base_path_for(sys.argv[sys.argv.index("--for") + 1]))
        return
    if "--slug" in sys.argv:
        print(slug_for(sys.argv[sys.argv.index("--slug") + 1]))
        return
    if "--list" in sys.argv:
        d, default, mapping = _cfg()
        for cl, s in mapping.items():
            print(f"{cl:32} -> {d}/{s}.json")
        print(f"{'(default / unmapped)':32} -> {d}/{default}.json")
        return
    print(__doc__)


if __name__ == "__main__":
    main()
