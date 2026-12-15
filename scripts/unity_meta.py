"""Check, and optionally write, Unity .meta files under Assets/.

Unity gives every asset and folder a .meta file holding its GUID. Headless agents and CI runners
cannot run Unity locally, so a file added without a .meta would get a random GUID in each CI run or
on another developer's machine. This tool generates missing .meta files with deterministic GUIDs
derived from the relative path and an optional namespace.

    python3 scripts/unity_meta.py --assets /path/to/Assets        # list missing and orphaned .meta files
    python3 scripts/unity_meta.py --assets /path/to/Assets --fix  # write missing ones (never overwrites existing)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DEFAULT_IGNORED = {"StreamingAssets/data", "StreamingAssets/data.meta"}


def default_assets_dir() -> Path:
    cwd = Path.cwd()
    if (cwd / "Assets").is_dir():
        return cwd / "Assets"
    if (cwd / "unity" / "Assets").is_dir():
        return cwd / "unity" / "Assets"
    return cwd / "Assets"

FOLDER = """fileFormatVersion: 2
guid: {guid}
folderAsset: yes
DefaultImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

SCRIPT = """fileFormatVersion: 2
guid: {guid}
MonoImporter:
  externalObjects: {{}}
  serializedVersion: 2
  defaultReferences: []
  executionOrder: 0
  icon: {{instanceID: 0}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

ASMDEF = """fileFormatVersion: 2
guid: {guid}
AssemblyDefinitionImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

NATIVE = """fileFormatVersion: 2
guid: {guid}
NativeFormatImporter:
  externalObjects: {{}}
  mainObjectFileID: 11400000
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

DEFAULT = """fileFormatVersion: 2
guid: {guid}
DefaultImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

TEXT = """fileFormatVersion: 2
guid: {guid}
TextScriptImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

SHADER = """fileFormatVersion: 2
guid: {guid}
ShaderImporter:
  externalObjects: {{}}
  defaultTextures: []
  nonModifiableTextures: []
  preprocessorOverride: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

SHADER_INCLUDE = """fileFormatVersion: 2
guid: {guid}
ShaderIncludeImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

AUDIO = """fileFormatVersion: 2
guid: {guid}
AudioImporter:
  externalObjects: {{}}
  serializedVersion: 7
  defaultSettings:
    serializedVersion: 2
    loadType: 0
    sampleRateSetting: 0
    sampleRateOverride: 44100
    compressionFormat: 1
    quality: 1
    conversionMode: 0
    preloadAudioData: 0
  platformSettingOverrides: {{}}
  forceToMono: 0
  normalize: 1
  loadInBackground: 0
  ambisonic: 0
  3D: 1
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

BY_SUFFIX = {".cs": SCRIPT, ".asmdef": ASMDEF, ".asmref": ASMDEF, ".asset": NATIVE,
             ".json": TEXT, ".txt": TEXT, ".md": TEXT, ".csv": TEXT,
             ".shader": SHADER, ".hlsl": SHADER_INCLUDE,
             ".ogg": AUDIO, ".wav": AUDIO}


def guid_for(rel: str, namespace: str = "unity-offline-check") -> str:
    return hashlib.md5(f"{namespace}:{rel}".encode("utf-8")).hexdigest()


def skipped(rel: str, ignored: set[str] | None = None) -> bool:
    parts = rel.split("/")
    if any(p.startswith(".") or p.endswith("~") for p in parts):
        return True
    active_ignored = DEFAULT_IGNORED if ignored is None else ignored
    return any(rel == i or rel.startswith(i + "/") for i in active_ignored)


def scan(assets: Path | None = None, ignored: set[str] | None = None) -> tuple[list[Path], list[Path]]:
    """Return (assets missing a .meta, .meta files with no asset)."""
    assets_dir = (assets or default_assets_dir()).resolve()
    missing, orphans = [], []
    if not assets_dir.is_dir():
        return missing, orphans
    names = {p.relative_to(assets_dir).as_posix() for p in assets_dir.rglob("*")}
    for rel in sorted(names):
        if skipped(rel, ignored):
            continue
        path = assets_dir / rel
        if path.suffix == ".meta":
            if rel[:-5] not in names or not path.with_suffix("").exists():
                orphans.append(path)
        elif rel + ".meta" not in names or not path.with_name(path.name + ".meta").exists():
            missing.append(path)
    return missing, orphans


def meta_text(path: Path, assets: Path | None = None, namespace: str = "unity-offline-check") -> str:
    assets_dir = (assets or default_assets_dir()).resolve()
    rel = path.resolve().relative_to(assets_dir).as_posix()
    template = FOLDER if path.is_dir() else BY_SUFFIX.get(path.suffix, DEFAULT)
    return template.format(guid=guid_for(rel, namespace=namespace))


def _display(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check and generate Unity .meta files offline.")
    parser.add_argument("--assets", type=Path, default=None,
                        help="Path to the Unity Assets directory (default: ./Assets or ./unity/Assets)")
    parser.add_argument("--json", action="store_true", help="Report missing, orphaned, and fixed paths as JSON")
    parser.add_argument("--fix", action="store_true",
                        help="Write missing .meta files using deterministic GUIDs")
    parser.add_argument("--namespace", default="unity-offline-check",
                        help="Namespace prefix for deterministic GUID hashing (default: unity-offline-check)")
    parser.add_argument("--ignore", action="append", default=[],
                        help="Relative path prefix under Assets/ to ignore (repeatable)")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Print only problems and the final result line (no effect with --json)")
    args = parser.parse_args(argv)

    assets_dir = (args.assets if args.assets is not None else default_assets_dir()).resolve()
    if not assets_dir.is_dir():
        print(f"unity_meta: Assets directory not found: {assets_dir}", file=sys.stderr)
        return 2

    root = assets_dir.parent
    ignored = set(DEFAULT_IGNORED) | {item.strip("/") for item in args.ignore if item.strip("/")}
    missing, orphans = scan(assets_dir, ignored)
    fixed = []
    if args.fix:
        orphan_names = {p.as_posix().casefold() for p in orphans}
        still_missing = []
        for path in missing:
            meta = Path(str(path) + ".meta")
            if meta.as_posix().casefold() in orphan_names:
                still_missing.append(path)  # Preserve the existing GUID for a case-only rename.
                continue
            try:
                with meta.open("x", encoding="utf-8", newline="\n") as output:
                    output.write(meta_text(path, assets_dir, namespace=args.namespace))
            except FileExistsError:
                still_missing.append(path)
                continue
            fixed.append(_display(meta, root))
            if not args.json and not args.quiet:
                print(f"wrote {_display(path, root)}.meta")
        missing = still_missing
    if args.json:
        print(json.dumps({
            "missing": [_display(path, root) for path in missing],
            "orphans": [_display(path, root) for path in orphans],
            "fixed": fixed,
        }))
        return int(bool(missing or orphans))
    for path in missing:
        print(f"missing .meta: {_display(path, root)}")
    for path in orphans:
        print(f"orphaned .meta (its asset is gone): {_display(path, root)}")
    wrote = f"; wrote {len(fixed)} with --fix" if fixed else ""
    if missing or orphans:
        if not args.quiet:
            print("Correct case-only .meta renames, delete true orphans, then re-run with --fix")
        print(f"unity_meta: FAILED: {len(missing)} missing, {len(orphans)} orphaned .meta file(s){wrote}")
        return 1
    print(f"unity_meta: all passed: no missing or orphaned .meta files{wrote}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
