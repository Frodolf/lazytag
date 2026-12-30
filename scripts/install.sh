#!/usr/bin/env bash
# lazytag installieren — für Ausprobieren ohne manuelles venv.
# Bevorzugt pipx (CLI global, isoliert). Sonst .venv im Projektverzeichnis.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

warn() { printf 'Hinweis: %s\n' "$*" >&2; }
die() { printf 'Fehler: %s\n' "$*" >&2; exit 1; }

# Python ≥ 3.11 (pyproject.toml)
if ! command -v python3 >/dev/null 2>&1; then
  die "python3 fehlt. Bitte Python ≥ 3.11 installieren."
fi
py_minor="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' \
  || die "Python ≥ 3.11 nötig, gefunden: ${py_minor}"

for cmd in exiftool chafa; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    warn "${cmd} nicht im PATH — für Prüfung bzw. IPTC später nötig (z. B. Paket exiftool/chafa)."
  fi
done

if command -v pipx >/dev/null 2>&1; then
  # Ein Befehl lazytag im PATH, getrennt vom System-Python.
  pipx install --force "$ROOT"
  echo
  echo "Fertig. Test ohne Strata:"
  echo "  LAZYTAG_PROVIDER=test lazytag preview . -o vorschlaege.json"
  exit 0
fi

warn "pipx nicht gefunden — lege .venv an (empfohlen für Ausprobieren: pipx installieren, z. B. Paket pipx)."
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .

echo
echo "Fertig. Vor jedem Aufruf:"
echo "  source ${ROOT}/.venv/bin/activate"
echo
echo "Test ohne Strata:"
echo "  LAZYTAG_PROVIDER=test lazytag preview . -o vorschlaege.json"