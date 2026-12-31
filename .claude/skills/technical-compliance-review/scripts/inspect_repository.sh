#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || ! -d "$1" ]]; then
  echo "Usage: $0 <existing-repository-path>" >&2
  exit 2
fi

repo="$(cd "$1" && pwd)"
if ! git -C "$repo" rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "Refusing: path is not inside a Git working tree." >&2
  exit 1
fi

printf 'Repository: %s\n' "$repo"
printf '\nGit status (porcelain):\n'
git -C "$repo" --no-pager status --short
printf '\nTracked paths (names only):\n'
git -C "$repo" --no-pager ls-files
