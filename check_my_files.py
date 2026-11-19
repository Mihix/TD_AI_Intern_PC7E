"""Checks that your files are in the right place and the right format before you hand in.
It does NOT check whether your answers are correct.

    python check_my_files.py            (run from the top folder of your submission)
    python check_my_files.py path/to/submission
"""

import json
import struct
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
problems, ok = [], []
FIELDS = {
    "listing_type": ("room", "apartment", "house"),
    "furnished": ("yes", "partly", "no", None),
    "view": ("sea", "lake", "garden", "city", "mountain", None),
}


def need(path):
    if (root / path).exists():
        ok.append(path)
        return True
    problems.append(f"missing: {path}")
    return False


def check_answers(path, expected_count=None):
    try:
        data = json.loads((root / path).read_text(encoding="utf-8"))
    except Exception as e:
        problems.append(f"{path}: not valid JSON ({e})")
        return
    if not isinstance(data, list):
        problems.append(f"{path}: must be a list of objects")
        return
    if expected_count and len(data) != expected_count:
        problems.append(f"{path}: has {len(data)} entries, expected {expected_count}")
    for item in data:
        where = f"{path} id={item.get('id')!r}"
        if not isinstance(item.get("id"), str):
            problems.append(f"{where}: needs an 'id'")
        for field, allowed in FIELDS.items():
            if field not in item:
                problems.append(f"{where}: missing '{field}'")
            elif item[field] not in allowed:
                problems.append(f"{where}: '{field}' must be one of {allowed}")
        for field in ("bedrooms", "bathrooms"):
            v = item.get(field, "missing")
            if v == "missing":
                problems.append(f"{where}: missing '{field}'")
            elif v is not None and not (isinstance(v, int) and not isinstance(v, bool)):
                problems.append(f"{where}: '{field}' must be a whole number or null")
        v = item.get("floor_area_m2", "missing")
        if v == "missing":
            problems.append(f"{where}: missing 'floor_area_m2'")
        elif v is not None and not isinstance(v, (int, float)):
            problems.append(f"{where}: 'floor_area_m2' must be a number or null")


listings = root / "part1" / "listings.json"
count = len(json.loads(listings.read_text(encoding="utf-8"))) if listings.exists() else 40
if need("part1/results.json"):
    check_answers("part1/results.json", count)
if need("part1/my_labels.json"):
    check_answers("part1/my_labels.json", 10)

if need("part2/build.py") and need("part2/out.glb"):
    raw = (root / "part2" / "out.glb").read_bytes()
    if raw[:4] != b"glTF":
        problems.append("part2/out.glb: not a GLB file")
    else:
        size = struct.unpack("<I", raw[12:16])[0]
        info = json.loads(raw[20:20 + size])
        if "KHR_draco_mesh_compression" in info.get("extensionsUsed", []):
            problems.append("part2/out.glb: please export without Draco compression")
        names = [n.get("name", "") for n in info.get("nodes", [])]
        walls = [n for n in names if n.startswith("Wall_")]
        floors = [n for n in names if n.startswith("Floor_")]
        print(f"GLB objects: {len(walls)} named Wall_*, {len(floors)} named Floor_*")
if need("part2/warnings.json"):
    try:
        w = json.loads((root / "part2" / "warnings.json").read_text(encoding="utf-8"))
        if not isinstance(w, list) or any(not isinstance(x, dict) or "id" not in x for x in w):
            problems.append("part2/warnings.json: must be a list of {\"id\": ..., \"problem\": ...}")
    except Exception as e:
        problems.append(f"part2/warnings.json: not valid JSON ({e})")
if not any((root / "part2").glob("screenshot.*")):
    problems.append("missing: part2/screenshot.png (or .jpg)")
need("REPORT.md")
need("AI_LOG.md")

print(f"Found: {', '.join(ok) or 'nothing'}")
if problems:
    print("\nFix these before you hand in:")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("\nAll files look right. Good luck!")
