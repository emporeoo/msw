"""Build a virtual-path -> recovered blob index (read-only; recovered code is never imported)."""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "private"


def main():
    man = json.loads((ROOT / "recovered-client/original_manifest.json").read_text(encoding="utf-8"))
    idx = {}
    for blob, rec in man["inputs"].items():
        vf = rec.get("virtual_filename") or ""
        vf = vf.replace("\\", "/")
        m = re.search(r"/script/full/script/(.*)$", vf)
        v = m.group(1) if m else vf
        if rec.get("py"):
            idx[v] = {"py": "recovered-client/" + rec["py"], "sha256": rec["sha256"]["py"]}
    OUT.mkdir(exist_ok=True)
    (OUT / "virtual_index.json").write_text(json.dumps(dict(sorted(idx.items())), indent=0), encoding="utf-8")
    print(len(idx))


if __name__ == "__main__":
    main()
