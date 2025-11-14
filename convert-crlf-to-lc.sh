#!/usr/bin/env bash

# Find all CRLF text files, skipping .git directory
mapfile -t files < <(
  find . -type f ! -path '*/.git/*' -exec file --mime {} \; \
  | grep -i 'crlf' \
  | cut -d: -f1
)

total=${#files[@]}
count=0

if [[ $total -eq 0 ]]; then
  echo "✅ No CRLF line endings found. Everything is clean."
  exit 0
fi

echo "🔧 Converting $total file(s) from CRLF to LF..."

for file in "${files[@]}"; do
  # Safety: only process regular files
  if [[ -f "$file" ]]; then
    sed -i 's/\r$//' "$file"
    ((count++))
    percent=$((count * 100 / total))
    printf "\rProgress: %3d%% (%d/%d) ➜ %s" "$percent" "$count" "$total" "$file"
  fi
done

echo -e "\n✅ Done. Converted $total file(s) to LF line endings."

