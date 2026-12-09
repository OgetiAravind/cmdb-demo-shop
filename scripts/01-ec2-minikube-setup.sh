#!/usr/bin/env bash
# Run ON the EC2 instance (Ubuntu 22.04 / 24.04) as the normal "ubuntu" user, NOT root.
# Installs Docker, kubectl and minikube, then starts a minikube cluster.
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  echo "Do not run as root. minikube's docker driver refuses root. Run as the ubuntu user." >&2
  exit 1
fi

echo "==> Checking host resources (8 GB RAM / 30 GB disk expected)"
echo "RAM:  $(free -h | awk '/^Mem:/ {print $2}')"
echo "Disk: $(df -h / | awk 'NR==2 {print $4 " free of " $2}')"

echo "==> Adding a 2 GB swap file as a safety net (skipped if swap already exists)"
if [ "$(swapon --show | wc -l)" -eq 0 ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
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
# Budget for an 8 GB / 30 GB host: minikube gets 4 GB RAM, leaving ~3 GB for Ubuntu, Docker and the
# Docker image store. --disk-size is not enforced by the docker driver, so the 30 GB root disk is the limit.
sudo -u "$USER" -g docker env HOME="$HOME" minikube start \
  --driver=docker --cpus=2 --memory=4096

minikube status
kubectl get nodes

echo
echo "Done. If 'docker ps' says permission denied, log out and back in (docker group change), then re-run."
