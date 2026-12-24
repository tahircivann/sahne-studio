"""List the part catalog and keep katalog/kilit.txt in step with it.

python -m tools.lesson.katalog           parts with their parameters and points
python -m tools.lesson.katalog --kilit   add new part versions to the lock. A changed published one is refused.
"""
import argparse
import sys

from .geometry import CATALOG, Catalog

LOCK = CATALOG / "kilit.txt"


def locked(path=LOCK):
    rows = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                key, digest = line.split()
                rows[key] = digest
    return rows


def compare(catalog, lock):
    """The current hashes, then new part versions, changed published ones and removed ones."""
    current = dict(row.split() for row in catalog.published())
    new = sorted(set(current) - set(lock))
    changed = sorted(k for k in set(current) & set(lock) if current[k] != lock[k])
    removed = sorted(set(lock) - set(current))
    return current, new, changed, removed


def following(catalog, key):
    """The version to add instead of changing a published one, e.g. elektronik/motor@2."""
    sheet, part = key.split("/")
    name = part.split("@")[0]
    versions = [int(k.split("@")[1]) for k in catalog.sheet(sheet)["parts"] if k.split("@")[0] == name]
    return f"{sheet}/{name}@{max(versions) + 1}"


def describe(catalog):
    for path in sorted(catalog.folder.glob("*.yaml")):
        data = catalog.sheet(path.stem)
        print(f"\n{path.stem} • ölçüler {data['unit']}")
        for part, raw in sorted(data["parts"].items()):
            print(f"  {path.stem}/{part}  {raw.get('title', '') if isinstance(raw, dict) else ''}")
            if not isinstance(raw, dict):
                continue
            for name, spec in (raw.get("params") or {}).items():
                span = f"  {spec['min']:g}–{spec['max']:g}" if "min" in spec and "max" in spec else ""
                choices = "  " + " / ".join(map(str, spec["choices"])) if "choices" in spec else ""
                print(f"      {name} = {spec['default']}{span}{choices}")
            if raw.get("points"):
                print("      noktalar: " + ", ".join(raw["points"]))


def main():
    parser = argparse.ArgumentParser(description="Parça kataloğunu listele ve kilit dosyasını denetle")
    parser.add_argument("--kilit", action="store_true", help="Yeni sürümleri katalog/kilit.txt dosyasına ekle")
    args = parser.parse_args()
    catalog = Catalog()
    try:
        current, new, changed, removed = compare(catalog, locked())
        if not args.kilit:
            describe(catalog)
            print()
    except (ValueError, OSError) as exc:
        sys.exit(f"Katalog okunamadı • {exc}")
    for key in changed:
        print(f"Değişti • {key} • yayımlanmış sürümü geri al ve değişikliği {following(catalog, key)} olarak ekle")
    for key in removed:
        print(f"Silindi • {key} • eski bölümler bu sürümü kullanıyor olabilir, geri ekle")
    if changed or removed:
        sys.exit(1)
    if args.kilit and new:
        with LOCK.open("a", encoding="utf-8") as lock:
            lock.writelines(f"{key} {current[key]}\n" for key in new)
    for key in new:
        print(f"Kilide eklendi • {key}" if args.kilit else f"Yeni • {key} • yayımlamadan önce --kilit ile ekle")
    if not new:
        print(f"Kilit güncel • {len(current)} parça sürümü")


if __name__ == "__main__":
    main()
