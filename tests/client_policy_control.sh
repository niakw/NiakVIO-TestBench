#!/usr/bin/env bash
set -euo pipefail

# The source directory contains the two unmodified upstream Kotlin files.
source_dir="${1:?pass the directory containing the pinned NuvioTV policy sources}"
bench_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
startup="$source_dir/PlayerStartupPlaybackPolicy.kt"
live="$source_dir/LivePlaybackUiPolicy.kt"
[[ "$(git hash-object "$startup")" == 43f24194527412c640534dfe03975fb6189006b2 ]]
[[ "$(git hash-object "$live")" == d4d8b7702165e4053bf7ecf6bc7e9be45f327d0d ]]
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
kotlinc "$startup" "$live" "$bench_dir/ClientPolicyControl.kt" -include-runtime -d "$work/client-policy.jar"
java -jar "$work/client-policy.jar"
