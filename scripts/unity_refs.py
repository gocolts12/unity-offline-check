"""Read-only GUID checks for text-serialized Unity assets."""

import argparse
import json
import re
from pathlib import Path

from unity_meta import default_assets_dir, skipped

BUILTINS = {
    "00000000000000000000000000000000",
    "0000000000000000e000000000000000",
    "0000000000000000f000000000000000",
}
GUID = r"[0-9a-fA-F]{32}"
REFERENCE = re.compile(rf"(?:^\s*(?:-\s+)?|[{{,]\s*)guid:\s*({GUID})(?=\s*[,}}]|\s*$)")
EMPTY_SCRIPT = re.compile(r"^\s*m_Script:\s*\{\s*fileID:\s*0\s*\}\s*$")
# Unity emits object references as mappings. Don't interpret quoted user text.
LITERAL = re.compile(r'''"(?:\\.|[^"\\])*"|'(?:''|[^'])*'|(?:^|\s)#.*''')


def metadata_guids(root: Path):
    for meta in root.rglob("*.meta"):
        if meta.is_symlink() or not meta.is_file() or not meta.with_suffix("").exists():
            continue
        with meta.open(encoding="utf-8-sig", errors="replace") as stream:
            for line in stream:
                match = re.fullmatch(rf"guid:\s*({GUID})\s*", line)
                if match:
                    yield match[1].lower()
                    break


def scan(assets: Path, known: set[str], ignored: set[str]):
    for path in sorted(assets.rglob("*")):
        if path.suffix.lower() not in {".prefab", ".unity", ".asset"}:
            continue
        if path.is_symlink() or not path.is_file() or skipped(path.relative_to(assets).as_posix(), ignored):
            continue
        name = path.relative_to(assets.parent).as_posix()
        with path.open("rb") as stream:
            if not stream.read(9).removeprefix(b"\xef\xbb\xbf").startswith(b"%YAML "):
                continue
            stream.seek(0)
            for number, raw in enumerate(stream, 1):
                line = LITERAL.sub("", raw.decode("utf-8", errors="replace"))
                if EMPTY_SCRIPT.fullmatch(line):
                    yield dict(path=name, line=number, guid=None, message="missing script")
                for match in REFERENCE.finditer(line):
                    guid = match[1].lower()
                    if guid not in known:
                        message = "missing script" if line.lstrip().startswith("m_Script:") else "unresolved GUID"
                        yield dict(path=name, line=number, guid=guid, message=message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="Unity project root (default: . or ./unity)")
    parser.add_argument("--allow-guid", action="append", default=[], help="External GUID to accept (repeatable)")
    parser.add_argument("--ignore", action="append", default=[], help="Path under Assets to skip (repeatable)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("-q", "--quiet", action="store_true")
    args = parser.parse_args()
    assets = args.project / "Assets" if args.project else default_assets_dir()
    if not assets.is_dir():
        parser.error(f"Assets directory not found: {assets}")
    if any(not re.fullmatch(GUID, value) for value in args.allow_guid):
        parser.error("--allow-guid requires exactly 32 hexadecimal digits")

    known = BUILTINS.union(value.lower() for value in args.allow_guid)
    try:
        known.update(metadata_guids(assets))
        packages = assets.parent / "Packages"
        if packages.is_dir():
            known.update(metadata_guids(packages))
        broken = list(scan(assets, known, {item.strip("/") for item in args.ignore}))
    except OSError as exc:
        parser.error(str(exc))

    if args.json:
        print(json.dumps({"broken": broken}, indent=2))
    else:
        if not args.quiet:
            print(f"Checking Unity references under {assets}")
        for row in broken:
            print(f"{row['path']}:{row['line']}: {row['message']} {row['guid'] or ''}".rstrip())
        print(f"unity_refs: {'FAIL' if broken else 'PASS'} ({len(broken)} broken references)")
    return int(bool(broken))


if __name__ == "__main__":
    raise SystemExit(main())
