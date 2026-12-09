```bash
#!/usr/bin/env bash

# ServiceNow CMDB Synchronization
# Runs after the application is deployed on Minikube.
# Secrets must be provided through environment variables.
# Never hard-code credentials in this script.

set -euo pipefail

echo "=========================================="
echo " Starting ServiceNow CMDB Synchronization"
echo "=========================================="

# Validate required ServiceNow configuration
: "${SN_INSTANCE:?Set SN_INSTANCE, e.g. https://dev12345.service-now.com}"

if [[ -z "${SN_TOKEN:-}" && ( -z "${SN_USER:-}" || -z "${SN_PASSWORD:-}" ) ]]; then
    echo "ERROR: Configure either SN_TOKEN or SN_USER and SN_PASSWORD."
    exit 1
fi

# Application and infrastructure configuration
export HOST_NAME="${HOST_NAME:-minikube-ec2-01}"
export HOST_IP="${HOST_IP:-$(hostname -I | awk '{print $1}')}"
export APP_VERSION="${APP_VERSION:-1.0.0}"

echo "ServiceNow Instance : ${SN_INSTANCE}"
echo "EC2 Host            : ${HOST_NAME}"
echo "Host IP             : ${HOST_IP}"
echo "Application Version : ${APP_VERSION}"

# Check Python installation
if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: Python3 is required."
    exit 1
fi

# Create virtual environment if it does not exist
if [[ ! -d ".venv-sn" ]]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv-sn
fi

# Activate virtual environment
# shellcheck disable=SC1091
source .venv-sn/bin/activate

# Install required dependency
echo "Installing Python dependencies..."
python -m pip install --quiet --upgrade pip
python -m pip install --quiet requests

# Execute CMDB synchronization
echo "Synchronizing Configuration Items and relationships..."

python tools/servicenow_cmdb.py sync

echo "=========================================="
echo " ServiceNow CMDB Sync Completed"
echo "=========================================="

deactivate
```
