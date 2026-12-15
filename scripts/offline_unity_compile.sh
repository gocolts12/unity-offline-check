#!/usr/bin/env bash
# Compile-check Unity C# on a machine with no Unity license. Useful for AI coding agents and Linux CI.
#
#   scripts/offline_unity_compile.sh --project /path/to/unity-project
#   scripts/offline_unity_compile.sh --help
#
# What it does: extracts Unity's own assemblies (and the Input System and Test Framework sources)
# out of a GameCI Docker image (`unityci/editor:ubuntu-6000.3.28f1-base-3` by default) once, keeps them
# in a cache folder, writes throwaway .csproj files for every .asmdef under Assets/, and compiles them
# with the .NET 8 SDK as netstandard2.1 and C# 9 with Unity's defines. It compiles twice, like Unity:
# once as the editor and test runner see the game, once as the Windows player does (no Editor code, no tests).
#
# It catches wrong API names, wrong signatures, missing usings, and Editor code leaking into the player.
# It does NOT run anything, and it does not know URP/HDRP shaders, scenes, or serialized assets.
#
# Exit status: 0 compiled clean; 1 compile errors; 2 setup problem (no docker, no image, no dotnet).
set -u -o pipefail

IMAGE_TAG="ubuntu-6000.3.28f1-base-3"
IMAGE_REPO="unityci/editor"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL_DIR="$SCRIPT_DIR/offline_unity_compile"
if [ -d "$PWD/Assets" ]; then
  PROJECT="$PWD"
elif [ -d "$PWD/unity/Assets" ]; then
  PROJECT="$PWD/unity"
else
  PROJECT="$PWD"
fi
CACHE_ROOT="${UNITY_OFFLINE_CACHE:-$HOME/.cache/unity-offline-check}"
CACHE_OVERRIDE=""
KEEP=0
VERBOSE=0
QUIET=0

usage() {
  cat <<USAGE
Usage: scripts/offline_unity_compile.sh [options]
  --project DIR     Unity project folder containing Assets/ (default: . or ./unity)
  --image-tag TAG   GameCI unityci/editor tag (default: $IMAGE_TAG)
  --cache DIR       where extracted Unity files are kept (default: $CACHE_ROOT/<image-tag>)
                    also configurable via UNITY_OFFLINE_CACHE. The first run fills it (~1 GB pull).
  --keep            keep the generated project folder and print its path
  --verbose         print every compiler message, not just errors
  -q, --quiet       print only errors and the final RESULT line
  --help
Needs: docker (only to fill the cache), the .NET 8 SDK, python3.
USAGE
}

while [ $# -gt 0 ]; do
  case "$1" in
    --project) PROJECT="$(cd "$2" && pwd)"; shift 2 ;;
    --image-tag) IMAGE_TAG="$2"; shift 2 ;;
    --cache) CACHE_OVERRIDE="$2"; shift 2 ;;
    --keep) KEEP=1; shift ;;
    --verbose) VERBOSE=1; shift ;;
    --quiet|-q) QUIET=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done
if [ "$VERBOSE" = 1 ] && [ "$QUIET" = 1 ]; then
  echo "--quiet and --verbose cannot be used together" >&2; usage >&2; exit 2
fi

CACHE="${CACHE_OVERRIDE:-$CACHE_ROOT/$IMAGE_TAG}"

# say is for progress and hints, which --quiet hides. Errors and the RESULT line are printed directly.
say() { [ "$QUIET" = 1 ] || printf '%s\n' "$*"; }
die() { printf 'SETUP PROBLEM: %s\n' "$*" >&2; exit 2; }

[ -d "$PROJECT/Assets" ] || die "no Assets folder in $PROJECT"
command -v python3 >/dev/null || die "python3 is not installed"

# ---- dotnet ------------------------------------------------------------------------------------
if ! command -v dotnet >/dev/null; then
  if [ "$(id -u)" = 0 ] && command -v apt-get >/dev/null; then
    say "Installing the .NET 8 SDK (apt-get install dotnet-sdk-8.0)..."
    { apt-get update -qq && apt-get install -y -qq dotnet-sdk-8.0; } >/dev/null 2>&1 || true
  fi
  command -v dotnet >/dev/null || die "the .NET 8 SDK is missing. Install it: apt-get install -y dotnet-sdk-8.0"
fi
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 DOTNET_GENERATE_ASPNET_CERTIFICATE=false

# ---- fill the cache once --------------------------------------------------------------------------
fill_cache() {
  command -v docker >/dev/null || die "docker is missing, and the cache at $CACHE is empty"
  if ! docker info >/dev/null 2>&1; then
    if [ "$(id -u)" = 0 ] && command -v dockerd >/dev/null; then
      say "Starting dockerd..."
      (dockerd >/tmp/offline_unity_compile_dockerd.log 2>&1 &)
      for _ in $(seq 1 30); do docker info >/dev/null 2>&1 && break; sleep 1; done
    fi
    docker info >/dev/null 2>&1 || die "the docker daemon is not running (start it, or run as root so this script can)"
  fi

  # mirror.gcr.io first: Docker Hub answers 429 (rate limit) at times, and the mirror has its own quota
  # that sometimes runs out, so each source gets retries with a pause. The exit status is checked, and so
  # is the image itself, because a failed pull can leave a half-pulled layer behind.
  local image="" src attempt
  for src in "mirror.gcr.io/$IMAGE_REPO" "$IMAGE_REPO"; do
    for attempt in 1 2 3; do
      say "Pulling $src:$IMAGE_TAG (attempt $attempt)..."
      if docker pull "$src:$IMAGE_TAG" >/tmp/offline_unity_compile_pull.log 2>&1 \
         && docker image inspect "$src:$IMAGE_TAG" >/dev/null 2>&1; then
        image="$src:$IMAGE_TAG"; break 2
      fi
      [ "$QUIET" = 1 ] || tail -n 2 /tmp/offline_unity_compile_pull.log >&2
      sleep $((attempt * 30))
    done
  done
  [ -n "$image" ] || die "could not pull the Unity image from mirror.gcr.io or Docker Hub (see /tmp/offline_unity_compile_pull.log). Try again in a few minutes"

  local tmp cid
  tmp="$(mktemp -d)"
  cid="$(docker create "$image")" || die "docker create failed"
  local data="/opt/unity/Editor/Data"
  local ok=1
  docker cp "$cid:$data/Managed" "$tmp/Managed" >/dev/null || ok=0
  docker cp "$cid:$data/Resources/PackageManager/Editor/com.unity.inputsystem-1.20.1.tgz" "$tmp/inputsystem.tgz" >/dev/null || ok=0
  docker cp "$cid:$data/Resources/PackageManager/BuiltInPackages/com.unity.test-framework" "$tmp/test-framework" >/dev/null || ok=0
  docker cp "$cid:$data/Resources/PackageManager/BuiltInPackages/com.unity.ext.nunit/net40/unity-custom/nunit.framework.dll" "$tmp/nunit.framework.dll" >/dev/null || ok=0
  docker rm "$cid" >/dev/null 2>&1
  [ "$ok" = 1 ] || { rm -rf "$tmp"; die "the image did not have the files this script expects (Unity version changed?)"; }

  mkdir -p "$tmp/inputsystem" && tar -xzf "$tmp/inputsystem.tgz" -C "$tmp/inputsystem" && rm "$tmp/inputsystem.tgz"
  # keep only what the compile needs (the Managed folder alone is over 100 MB of which most is tooling)
  rm -rf "$CACHE"; mkdir -p "$CACHE/Managed"
  cp -r "$tmp/Managed/UnityEngine" "$CACHE/Managed/UnityEngine"
  cp "$tmp/Managed/Newtonsoft.Json.dll" "$CACHE/Managed/"
  mv "$tmp/inputsystem" "$CACHE/inputsystem"
  mv "$tmp/test-framework" "$CACHE/test-framework"
  mv "$tmp/nunit.framework.dll" "$CACHE/nunit.framework.dll"
  date -u +%FT%TZ > "$CACHE/.complete"
  rm -rf "$tmp"
  say "Cache filled: $CACHE"
}

if [ ! -f "$CACHE/.complete" ]; then
  say "First run on this machine: extracting Unity's assemblies from the GameCI image."
  fill_cache
else
  say "Using the Unity files cached in $CACHE"
fi

# ---- generate and compile -----------------------------------------------------------------------
WORK="$(mktemp -d "${TMPDIR:-/tmp}/unity-offline-check.XXXXXX")"
# --keep asked for this path, so --quiet still prints it
cleanup() { if [ "$KEEP" = 1 ]; then printf 'Generated projects kept in %s\n' "$WORK"; else rm -rf "$WORK"; fi; }
trap cleanup EXIT

# The generator prints only notes on stdout (asmdef references it skips), which --quiet hides; its errors go to stderr.
generate=(python3 -I "$TOOL_DIR/generate_projects.py" --project "$PROJECT" --cache "$CACHE" --out "$WORK" --stubs "$TOOL_DIR")
if [ "$QUIET" = 1 ]; then "${generate[@]}" >/dev/null; else "${generate[@]}"; fi \
  || die "could not generate the projects (see above)"

total_errors=0
declare -a report=()
for pass in editor player; do
  log="$WORK/$pass.log"
  say ""
  say "== Compiling the $pass assemblies (netstandard2.1, C# 9) =="
  dotnet build "$WORK/$pass/all.csproj" -nologo -v:q -clp:NoSummary -maxcpucount:1 -p:BuildInParallel=false >"$log" 2>&1
  status=$?
  # each error is reported once per project that hits it; keep one copy of each
  grep -E ' error [A-Z]+[0-9]+' "$log" | grep -v 'error MSB4181' | sed -E 's/ \[[^]]*\.csproj\]$//' | sort -u >"$WORK/$pass.errors"
  n=$(wc -l <"$WORK/$pass.errors" | tr -d ' ')
  if [ "$VERBOSE" = 1 ]; then cat "$log"; fi
  if [ "$n" -gt 0 ]; then
    cat "$WORK/$pass.errors"
    total_errors=$((total_errors + n))
  elif [ "$status" -ne 0 ]; then
    # dotnet failed without a C# error: restore, SDK, or disk trouble
    tail -n 30 "$log"
    die "dotnet build failed in the $pass pass without a compiler error (see above)"
  fi
  asms=$(python3 -I -c 'import json,sys;d=json.load(open(sys.argv[1]));print(len([p for p in d["passes"] if p["name"]==sys.argv[2]][0]["project_assemblies"]))' "$WORK/summary.json" "$pass")
  report+=("$pass pass: $asms project assemblies, $n error(s)")
done

say ""
say "== Summary =="
for line in "${report[@]}"; do say "$line"; done
if [ "$total_errors" -gt 0 ]; then
  printf '%s\n' "RESULT: FAIL, $total_errors compile error(s) in Unity C# ($PROJECT/Assets)."
  if grep -hq "Universal" "$WORK"/*.errors 2>/dev/null; then
    say "Hint: an error mentions URP. URP is stubbed ($TOOL_DIR/UrpStubs.cs); if your project uses a URP member the stub lacks, add it there."
  fi
  exit 1
fi
printf '%s\n' "RESULT: PASS. Unity C# compiles against $IMAGE_TAG (compile check only; nothing was run)."
exit 0
