#!/usr/bin/env bash
set -euo pipefail

# Exécute la suite de tests de contrat Schemathesis contre un projet back du lab.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SPEC="${OPENAPI_SPEC:-$ROOT_DIR/app/api/openapi.json}"
BASE_URL="${LAB_CONTRACT_URL:-http://127.0.0.1:8080}"
EXTRA_ARGS=()

usage() {
  cat <<'EOF'
Usage: lab/tools/contract_test.sh [--url URL] [--spec PATH] [-- ...schemathesis args]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --url) BASE_URL="$2"; shift 2 ;;
    --spec) SPEC="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    --) shift; EXTRA_ARGS+=("$@"); break ;;
    *) EXTRA_ARGS+=("$1"); shift ;;
  esac
done

if [[ ! -f "$SPEC" ]]; then
  echo "Spécification OpenAPI introuvable : $SPEC" >&2
  exit 1
fi

if command -v schemathesis >/dev/null 2>&1; then
  RUNNER=(schemathesis)
elif command -v uvx >/dev/null 2>&1; then
  RUNNER=(uvx schemathesis)
else
  echo "Installez schemathesis ou uv (uvx) pour lancer les tests de contrat." >&2
  exit 1
fi

exec "${RUNNER[@]}" run "$SPEC" --url "$BASE_URL" --checks all "${EXTRA_ARGS[@]}"
