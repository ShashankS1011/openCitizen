#!/usr/bin/env bash
# Sync full Unreal Engine 5.8 binary Content/ and dialogue packs from the
# invite-only OpenCitizen collaborator S3 bucket.
#
# Usage:
#   OPENCITIZEN_CONTENT_BUCKET=s3://<bucket-name> ./Tools/sync_dev_content.sh
#   OPENCITIZEN_CONTENT_BUCKET=s3://<bucket-name> AWS_PROFILE=myprofile ./Tools/sync_dev_content.sh --dryrun

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUCKET="${OPENCITIZEN_CONTENT_BUCKET:-}"

if [[ -z "${BUCKET}" ]]; then
  echo "Usage: OPENCITIZEN_CONTENT_BUCKET=s3://<bucket-name> $0 [extra aws s3 sync args]" >&2
  echo "Request collaborator S3 bucket access via https://github.com/adamkutak/openCitizen" >&2
  exit 2
fi

if ! command -v aws >/dev/null 2>&1; then
  echo "Error: AWS CLI ('aws') is required. Install from https://aws.amazon.com/cli/" >&2
  exit 1
fi

BUCKET="${BUCKET%/}"
echo "Syncing OpenCitizen dev content from ${BUCKET}/Content/ -> ${REPO_ROOT}/Content/"
aws s3 sync "${BUCKET}/Content/" "${REPO_ROOT}/Content/" "$@"

echo "Syncing MetaHumanCrowdContent plugin from ${BUCKET}/Plugins/MetaHumanCrowdContent/ -> ${REPO_ROOT}/Plugins/MetaHumanCrowdContent/"
mkdir -p "${REPO_ROOT}/Plugins/MetaHumanCrowdContent"
aws s3 sync "${BUCKET}/Plugins/MetaHumanCrowdContent/" "${REPO_ROOT}/Plugins/MetaHumanCrowdContent/" "$@"

echo "Sync complete. Run 'python3 Tools/build_v01_linux.py --check-only --strict-cpp' to verify."
