#!/usr/bin/env bash
# Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-6
#
# Usage: bash fetch-metadata-export.sh <app_url> <meta_dir>
#
# Arguments:
#   app_url   - base URL of the app to fetch metadata from (local or server)
#   meta_dir  - directory where JSON files will be stored (e.g. <app_name>/meta)
#
# Both arguments are required. Read them from agents.md before calling this script.

set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: bash fetch-metadata-export.sh <app_url> <meta_dir>" >&2
  exit 1
fi

APP_URL="${1%/}"   # strip trailing slash
META_DIR="$2"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && git rev-parse --show-toplevel)"
META_DIR_ABS="${REPO_ROOT}/${META_DIR}"
ZIP_FILE="${META_DIR_ABS}/metadata-export.zip"
EXPORT_URL="${APP_URL}/public/techdoc/metadata-export"

# Clean and recreate the metadata directory to ensure fresh content
echo "Cleaning metadata directory: ${META_DIR_ABS}"
rm -rf "${META_DIR_ABS}"
mkdir -p "${META_DIR_ABS}"

echo "Export URL: ${EXPORT_URL}"
echo "Meta dir:   ${META_DIR_ABS}"
echo ""
echo "Fetching structure export..."
curl -s -f \
  -X GET \
  "${EXPORT_URL}" \
  -o "${ZIP_FILE}"

echo "Download complete: ${ZIP_FILE}"

echo "Unzipping to ${META_DIR_ABS} ..."
unzip -o "${ZIP_FILE}" -d "${META_DIR_ABS}"

echo "Removing zip file ..."
rm -f "${ZIP_FILE}"

echo "Done. Contents of ${META_DIR_ABS}:"
ls -la "${META_DIR_ABS}"
