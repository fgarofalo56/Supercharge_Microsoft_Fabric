#!/usr/bin/env bash
# Generate docs/bicep-modules.md from the parameters in infra/modules/*/*.bicep.
#
# Usage:
#   scripts/generate-bicep-docs.sh           rewrite the page
#   scripts/generate-bicep-docs.sh --check   exit 1 if the page is out of date
set -euo pipefail
export LC_ALL=C # same file order on every machine

cd "$(dirname "$0")/.."
page="docs/bicep-modules.md"

render() {
  echo "# Bicep Modules"
  echo ""
  echo "Auto-generated documentation for Bicep modules."
  echo ""

  local dir file line
  for dir in infra/modules/*/; do
    echo "## $(basename "$dir")"
    echo ""
    for file in "$dir"*.bicep; do
      [ -f "$file" ] || continue
      echo "### $(basename "$file")"
      echo ""
      echo "**Parameters:**"
      while read -r line; do
        echo "- $line"
      done < <(tr -d '\r' <"$file" | grep -E "^@description|^param " || true)
      echo ""
    done
  done
}

case "${1:-}" in
  "")
    render >"$page"
    echo "Wrote $page"
    ;;
  --check)
    if ! diff -u --label "$page (committed)" --label "$page (generated)" \
      <(tr -d '\r' <"$page") <(render); then
      echo "$page is out of date. Run scripts/generate-bicep-docs.sh and commit the result." >&2
      exit 1
    fi
    echo "$page is up to date"
    ;;
  *)
    echo "usage: $0 [--check]" >&2
    exit 2
    ;;
esac
