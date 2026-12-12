# Kubernetes experiments

Works on Killercoda's two-node kubeadm playground and on local kind. All commands run from the repo root.

## 1. Deploy

Killercoda (the repo URL is a placeholder; use wherever you push this repository):

```bash
git clone https://github.com/kassvl/task3-terraform-k8s.git && cd task3-terraform-k8s
# or, without git:
# for f in 00-namespace 10-postgres 20-app; do curl -fsSLO https://raw.githubusercontent.com/kassvl/task3-terraform-k8s/main/k8s/$f.yaml; done

kubectl apply -f k8s/00-namespace.yaml -f k8s/10-postgres.yaml -f k8s/20-app.yaml
kubectl config set-context --current --namespace=pizzawsb
kubectl rollout status deploy/postgres
kubectl rollout status deploy/pizzawsb-app
kubectl get nodes
kubectl get pods -o wide
```

Screenshot: `kubectl get nodes` and `kubectl get pods -o wide` (3 app pods + postgres, spread over nodes).

Reach the app:

```bash
NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
curl -s http://$NODE_IP:30080/health
curl -s http://$NODE_IP:30080/ | grep -o 'container: [^)]*'
```

On kind the NodePort is mapped to the host, so use `http://localhost:30080` instead of `$NODE_IP:30080`
(`NODE_IP=localhost`). In Killercoda you can also open port 30080 through the "Traffic / Ports" menu.

### Image access

The image is `ghcr.io/kassvl/task3-terraform-k8s:latest`. If pods show `ImagePullBackOff`, the package is still private:
GitHub -> your profile -> Packages -> `task3-terraform-k8s` -> Package settings -> Change visibility -> Public.

kind fallback without GHCR:

```bash
docker build -t ghcr.io/kassvl/task3-terraform-k8s:latest .
kind load docker-image ghcr.io/kassvl/task3-terraform-k8s:latest --name pizzawsb
```

The manifest uses `imagePullPolicy: IfNotPresent`, so the loaded image is used as is.

Postgres uses `emptyDir`, so the task list is lost whenever the postgres pod is rescheduled. That is fine for the demo.

## 2. Self-healing

Terminal A:

```bash
kubectl get pods -l app=pizzawsb-app -w
```

Terminal B:

```bash
kubectl delete pod $(kubectl get pod -l app=pizzawsb-app -o name | head -1)
kubectl get events --sort-by=.lastTimestamp
kubectl describe deploy pizzawsb-app | grep -E 'Replicas|Events' -A6
```

Expected: a replacement pod appears within seconds and the Deployment is back at 3/3.
Screenshot: the `-w` output (Terminating + new ContainerCreating -> Running), the events list, `describe deploy`.

Crash simulation (the slim image has no `kill` binary, so signal PID 1 with Python):

```bash
kubectl exec $(kubectl get pod -l app=pizzawsb-app -o name | head -1) -c app -- \
  python -c "import os,signal; os.kill(1, signal.SIGTERM)"
kubectl get pods -l app=pizzawsb-app
```

Expected: the container restarts in place and the RESTARTS column of that pod becomes 1. Screenshot that column.

## 3. Horizontal scaling

```bash
kubectl scale deploy/pizzawsb-app --replicas=5
kubectl rollout status deploy/pizzawsb-app
kubectl get pods -l app=pizzawsb-app -o wide
kubectl get endpointslices
kubectl get endpoints pizzawsb-svc
for i in $(seq 20); do curl -s http://$NODE_IP:30080/ | grep -o 'container: [^)]*'; done | sort | uniq -c
```

Expected: 5 pods spread over the worker nodes, five endpoint IPs, and the curl loop shows several different pod names.
Screenshot: pods `-o wide`, endpoints / endpointslices, the `uniq -c` table.

Return to 3 replicas and wait for the pods to settle before the next experiment:

```bash
kubectl scale deploy/pizzawsb-app --replicas=3
kubectl rollout status deploy/pizzawsb-app
sleep 10
```

## 4. Rolling update

Terminal A (traffic generator; prints every non-200 response, then a summary):

```bash
for i in $(seq 160); do
  curl -s -o /dev/null -w '%{http_code}\n' --max-time 3 http://$NODE_IP:30080/health
  sleep 0.25
done | sort | uniq -c
```

Terminal B, while A runs:

```bash
kubectl set env deploy/pizzawsb-app APP_VERSION=v2
kubectl rollout status deploy/pizzawsb-app
kubectl rollout history deploy/pizzawsb-app
kubectl get pods -l app=pizzawsb-app
```

Expected: the summary in A shows only `200` (zero failures), because `maxUnavailable: 0` keeps all three ready pods
serving while one extra pod is added (`maxSurge: 1`).

Roll back:

```bash
kubectl rollout undo deploy/pizzawsb-app
kubectl rollout status deploy/pizzawsb-app
kubectl rollout history deploy/pizzawsb-app
```

Screenshot: the traffic summary, `rollout status`, `rollout history` before and after the undo.

## 5. Clean up

```bash
kubectl delete namespace pizzawsb
kind delete cluster --name pizzawsb   # kind only
```
