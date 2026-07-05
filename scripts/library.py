"""
library.py  -  persistent resume library for cluster reuse.

Stores ONE angle-tailored resume per cluster in library/, plus a manifest. Each cluster
tailors from its mapped SEGMENT base (see segment.py / config.filters.segments). A cluster
resume is reused across days/jobs until THAT cluster's segment base changes (hash mismatch),
at which point it is marked stale and regenerated.

Layout:
  library/manifest.json
  library/<cluster-slug>.tailored.json / .tailored.de.json / .pdf / .de.pdf

Commands:
  python library.py --status                  # show clusters: fresh / stale / missing
  python library.py --need "<Cluster Name>"    # exit 0 if it needs (re)generating, else 1
  python library.py --get  "<Cluster Name>"    # print JSON of stored file paths (for reuse)
  python library.py --base "<Cluster Name>"    # print the segment base file for this cluster
  python library.py --record "<Cluster Name>"  # mark cluster as built from its segment base
"""

import sys
import json
import hashlib
import datetime
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment import base_path_for  # cluster -> segments/<slug>.json

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "base" / "base-resume.json"
LIB = ROOT / "library"
MANIFEST = LIB / "manifest.json"


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def base_file(cluster):
    """The SEGMENT base a cluster tailors from; falls back to base-resume.json
    when no segments/ file exists (generic installs)."""
    p = ROOT / base_path_for(cluster)
    return p if p.exists() else BASE


def base_rel(cluster):
    """Fallback-aware base path, relative to project root (for the skill to read)."""
    return base_file(cluster).relative_to(ROOT).as_posix()


def base_hash(cluster):
    return hashlib.md5(base_file(cluster).read_bytes()).hexdigest()[:12]


def load_manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"base_hash": "", "clusters": {}}


def save_manifest(m):
    LIB.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


def files_for(cluster):
    s = slug(cluster)
    return {
        "json": f"library/{s}.tailored.json",
        "json_de": f"library/{s}.tailored.de.json",
        "pdf_en": f"library/{s}.pdf",
        "pdf_de": f"library/{s}.de.pdf",
    }


def needs(cluster):
    m = load_manifest()
    cur = base_hash(cluster)
    entry = m["clusters"].get(cluster)
    if not entry:
        return True
    if entry.get("base_hash") != cur:
        return True  # this cluster's segment base changed -> regenerate
    # all expected files must exist
    return not all((ROOT / p).exists() for p in files_for(cluster).values())


def record(cluster):
    m = load_manifest()
    m["clusters"][cluster] = {
        "base_hash": base_hash(cluster),
        "base_file": base_rel(cluster),
        "built_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "files": files_for(cluster),
    }
    save_manifest(m)


def main():
    if "--status" in sys.argv:
        m = load_manifest()
        if not m["clusters"]:
            print("  (library empty)")
        for cl, e in m["clusters"].items():
            cur = base_hash(cl)
            fresh = e.get("base_hash") == cur and all((ROOT / p).exists() for p in files_for(cl).values())
            state = "fresh" if fresh else "STALE -> regenerate"
            print(f"  {cl}: {state} (base {e.get('base_file', '?')} @ {cur}, built {e.get('built_at')})")
        return
    if "--need" in sys.argv:
        cl = sys.argv[sys.argv.index("--need") + 1]
        sys.exit(0 if needs(cl) else 1)
    if "--get" in sys.argv:
        cl = sys.argv[sys.argv.index("--get") + 1]
        print(json.dumps(files_for(cl), indent=2))
        return
    if "--base" in sys.argv:  # print the segment base file this cluster tailors from
        cl = sys.argv[sys.argv.index("--base") + 1]
        print(base_rel(cl))
        return
    if "--record" in sys.argv:
        cl = sys.argv[sys.argv.index("--record") + 1]
        record(cl)
        print(f"recorded '{cl}' from {base_rel(cl)} at base_hash {base_hash(cl)}")
        return
    print(__doc__)


if __name__ == "__main__":
    main()
