#!/usr/bin/env bash
# Run on the EC2 instance (or from the CI pipeline) after deployment.
# Secrets come from the environment. Do not hard-code them. Example: export from AWS Secrets Manager.
set -euo pipefail

: "${SN_INSTANCE:?e.g. https://dev12345.service-now.com}"
: "${SN_TOKEN:?OAuth bearer token for the integration user}"

export HOST_NAME="${HOST_NAME:-minikube-ec2-01}"
export HOST_IP="${HOST_IP:-$(hostname -I | awk '{print $1}')}"
export APP_VERSION="${APP_VERSION:-1.0.0}"

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }

python3 -m venv .venv-sn
# shellcheck disable=SC1091
source .venv-sn/bin/activate
pip install --quiet requests

python tools/servicenow_cmdb.py sync
python tools/servicenow_cmdb.py change --summary "Release cmdb-demo-shop ${APP_VERSION} to minikube"
