#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT

snapshot() {
    local variant="$1" repo="$2" commit="$3"
    shift 3
    local checkout="$scratch/$variant/$repo"
    local destination="$root/laravel-php/local-fastlara/$variant/$repo"

    mkdir -p "$checkout" "$destination"
    git -C "$checkout" init --quiet
    git -C "$checkout" fetch --quiet --depth=1 "https://github.com/FastLara/$repo.git" "$commit"
    test "$(git -C "$checkout" rev-parse FETCH_HEAD)" = "$commit"
    git -C "$checkout" archive FETCH_HEAD -- "$@" | tar -x -C "$destination"
    printf '%s %s %s\n' "$variant" "$repo" "$commit"
}

snapshot baseline framework 9c05ade745d08dfddcfcf3ea531b6e57bc15321f src config bin
snapshot baseline octane ade4af8ff15bb73738985765b02604ce0d44766d src config bin
snapshot baseline serializable-closure 4efba12f8227292a5f7249aefdac5fd8a19cb993 src
snapshot current framework b2a4c57b7f32c5d1b995007d9747362045fc2d6b src config bin
snapshot current octane ade4af8ff15bb73738985765b02604ce0d44766d src config bin
snapshot current serializable-closure 4efba12f8227292a5f7249aefdac5fd8a19cb993 src
