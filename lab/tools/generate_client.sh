#!/usr/bin/env bash
set -euo pipefail

# Génère un client typé de l'API Learnagement à partir d'app/api/openapi.json.
# Les fichiers générés sont placés dans lab/generated/ (ignoré par git, jamais commité).

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SPEC="${OPENAPI_SPEC:-$ROOT_DIR/app/api/openapi.json}"
OUT_BASE="${OPENAPI_OUT:-$ROOT_DIR/lab/generated}"

usage() {
  cat <<'EOF'
Usage: lab/tools/generate_client.sh <langage|all> [--spec PATH] [--out DIR]

Langages supportés : python, javascript, typescript, php, java, all
EOF
}

if [[ $# -lt 1 ]]; then
  usage
  exit 1
fi

LANG_ARG="$1"
shift

while [[ $# -gt 0 ]]; do
  case "$1" in
    --spec) SPEC="$2"; shift 2 ;;
    --out) OUT_BASE="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Option inconnue : $1" >&2; usage; exit 1 ;;
  esac
done

if [[ ! -f "$SPEC" ]]; then
  echo "Spécification OpenAPI introuvable : $SPEC" >&2
  exit 1
fi

generator_for() {
  case "$1" in
    python) echo "python" ;;
    javascript) echo "javascript" ;;
    typescript) echo "typescript-fetch" ;;
    php) echo "php" ;;
    java) echo "java" ;;
    *)
      echo "Langage non supporté : $1" >&2
      exit 1
      ;;
  esac
}

run_generator() {
  local lang="$1"
  local gen
  gen="$(generator_for "$lang")"
  local target="$OUT_BASE/$lang"
  mkdir -p "$target"

  if command -v openapi-generator-cli >/dev/null 2>&1; then
    openapi-generator-cli generate -i "$SPEC" -g "$gen" -o "$target"
  elif command -v npx >/dev/null 2>&1; then
    npx --yes @openapitools/openapi-generator-cli generate -i "$SPEC" -g "$gen" -o "$target"
  elif command -v podman >/dev/null 2>&1; then
    podman run --rm -v "$ROOT_DIR:/workspace:Z" openapitools/openapi-generator-cli \
      generate -i "/workspace/${SPEC#"$ROOT_DIR"/}" -g "$gen" -o "/workspace/${target#"$ROOT_DIR"/}"
  else
    echo "Installez openapi-generator-cli, npx ou podman pour générer le client." >&2
    exit 1
  fi
}

if [[ "$LANG_ARG" == "all" ]]; then
  for lang in python javascript typescript php java; do
    run_generator "$lang"
  done
else
  run_generator "$LANG_ARG"
fi
