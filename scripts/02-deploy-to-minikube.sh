#!/usr/bin/env bash
# Run ON the EC2 instance from the project root (the folder containing services/ and k8s/).
# Usage:
#   export POSTGRES_PASSWORD='...' CATALOG_DB_PASSWORD='...' ORDERS_DB_PASSWORD='...'
#   ./scripts/02-deploy-to-minikube.sh
set -euo pipefail

: "${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD}"
: "${CATALOG_DB_PASSWORD:?Set CATALOG_DB_PASSWORD}"
: "${ORDERS_DB_PASSWORD:?Set ORDERS_DB_PASSWORD}"

SERVICES=(catalog orders gateway frontend)
VERSION="1.0.0"

echo "==> Checking minikube"
minikube status >/dev/null || minikube start --driver=docker --cpus=2 --memory=4096

echo "==> Removing the old single-app deployment, if it exists"
kubectl delete deployment cmdb-demo-app --ignore-not-found
kubectl delete service cmdb-demo-app --ignore-not-found
kubectl delete secret app-db-secret --ignore-not-found

echo "==> Building service images inside minikube's Docker daemon"
eval "$(minikube docker-env)"
for svc in "${SERVICES[@]}"; do
  docker build -t "cmdb-${svc}:${VERSION}" "services/${svc}"
done
eval "$(minikube docker-env --unset)"

# Free disk: remove build cache and dangling layers left by the builds (keeps the tagged images).
eval "$(minikube docker-env)"
docker builder prune -f >/dev/null
docker image prune -f >/dev/null
eval "$(minikube docker-env --unset)"

echo "==> Creating/updating the database secret (passwords are not stored in git)"
kubectl create secret generic shop-db-secret \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=CATALOG_DB_PASSWORD="$CATALOG_DB_PASSWORD" \
  --from-literal=ORDERS_DB_PASSWORD="$ORDERS_DB_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f -

echo "==> Deploying Postgres (catalog and orders databases)"
kubectl apply -f k8s/postgres.yaml
kubectl rollout status deployment/postgres --timeout=180s

echo "==> Deploying catalog, orders, gateway and frontend"
kubectl apply -f k8s/services.yaml
kubectl apply -f k8s/frontend.yaml
for svc in "${SERVICES[@]}"; do
  kubectl rollout status "deployment/${svc}" --timeout=180s
done

kubectl get pods,svc
echo
echo "Deployed. Next: open a tunnel to the gateway (see README Phase 5)."
