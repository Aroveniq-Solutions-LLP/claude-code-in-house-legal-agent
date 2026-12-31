#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 3 || "$1" != "--sanitized" ]]; then
  echo "Usage: $0 --sanitized <new-output-directory> <explicit-sanitized-file>..." >&2
  echo "Operator must verify that inputs contain no secrets or personal/regulated data." >&2
  exit 2
fi

out="$2"
shift 2
if [[ -e "$out" ]]; then
  echo "Refusing to overwrite existing output directory: $out" >&2
  exit 1
fi
for file in "$@"; do
  if [[ ! -f "$file" ]]; then
    echo "Not a regular file: $file" >&2
    exit 1
  fi
done

mkdir -m 700 -- "$out"
for file in "$@"; do
  cp -- "$file" "$out/"
done
printf 'Copied %s explicitly selected file(s) to %s\n' "$#" "$out"
