#!/usr/bin/env bash
# Run ON the EC2 instance (Ubuntu 22.04 / 24.04) as the normal "ubuntu" user, NOT root.
# Installs Docker, kubectl and minikube, then starts a minikube cluster.
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  echo "Do not run as root. minikube's docker driver refuses root. Run as the ubuntu user." >&2
  exit 1
fi

echo "==> Installing base packages"
sudo apt-get update -y
sudo apt-get install -y ca-certificates curl gnupg conntrack

echo "==> Installing Docker"
if ! command -v docker >/dev/null 2>&1; then
  sudo install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -y
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin
fi
sudo usermod -aG docker "$USER"

echo "==> Installing kubectl"
if ! command -v kubectl >/dev/null 2>&1; then
  KVER="$(curl -L -s https://dl.k8s.io/release/stable.txt)"
  curl -fsSLo kubectl "https://dl.k8s.io/release/${KVER}/bin/linux/amd64/kubectl"
  sudo install -m 0755 kubectl /usr/local/bin/kubectl
  rm -f kubectl
fi

echo "==> Installing minikube"
if ! command -v minikube >/dev/null 2>&1; then
  curl -fsSLo minikube-linux-amd64 https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
  sudo install -m 0755 minikube-linux-amd64 /usr/local/bin/minikube
  rm -f minikube-linux-amd64
fi

echo "==> Starting minikube (docker driver)"
# Needs about 2 CPU and 4 GB RAM free for minikube itself; t3.large (2 vCPU / 8 GB) is the minimum.
sudo -u "$USER" -g docker env HOME="$HOME" minikube start \
  --driver=docker --cpus=2 --memory=4096 --disk-size=20g

minikube status
kubectl get nodes

echo
echo "Done. If 'docker ps' says permission denied, log out and back in (docker group change), then re-run."
