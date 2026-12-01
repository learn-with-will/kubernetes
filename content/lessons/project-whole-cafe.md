---
slug: project-whole-cafe
title: "Project: the whole café on Kubernetes"
topic: traffic-from-outside
kind: build
summary: "Put Track 2 together: the café's website, API and PostgreSQL with settings, a Secret, probes, resources, storage, a migration, a nightly report and a Gateway."
goal: "Assemble the café's complete manifests, apply them in dependency order, reach the site over HTTPS, and roll out an API update without failed orders."
requires: [http-routing, statefulsets, jobs, probe-design]
api: ["kubectl apply -f k8s/", "kubectl rollout restart", "kubectl wait"]
tags: [project, statefulsets, gateway-api, probes]
related: [project-cafe-on-your-cluster, http-routing, production-capstone]
---
## What you'll build

The Corner Café's ordering app as a real Kubernetes application, everything you built in Track 2 in one
folder, rebuilt from scratch:

- **`cafe-db`**: PostgreSQL 18 in a StatefulSet with its own volume, a headless Service, a readiness probe
  and Guaranteed resources (chapter 11).
- **`cafe-api`** 2.1: three copies, settings from a ConfigMap, the password from a Secret, an init
  container that waits for the database, readiness on `/ready`, liveness on `/health`, resources and a
  preStop pause (chapters 8 to 10).
- **`cafe-web`**: two copies of the website, forwarding `/api/` to the API.
- **A migration Job** and **the nightly report CronJob** (chapter 12).
- **A Gateway** on `cafe.localhost` with HTTPS and an HTTP redirect (chapter 13).
- **Namespace rules**: a LimitRange and a ResourceQuota (lesson 10.3).

When you're done, deleting the namespace and running one short script rebuilds the whole café, apart from
its data.

## Steps

**Step 1. Collect the files.** Your `k8s/` folder should now hold these, from the lessons named:

| File | From |
|---|---|
| `namespace.yaml` | 5.4 |
| `limits.yaml`, `quota.yaml` | 10.3 |
| `api-config.yaml`, `db-init.yaml`, `db-migrations.yaml` | 8.1, 12.1 |
| `db-service.yaml`, `db-statefulset.yaml` | 11.4 |
| `migrate-002.yaml` | 12.1 |
| `api-deployment.yaml`, `api-service.yaml` | below, 7.5 |
| `web-deployment.yaml`, `web-service.yaml` | below, 7.5 |
| `report-cronjob.yaml` | 12.2 |
| `gateway.yaml`, `routes.yaml` | 13.3 |

Delete the files that are no longer used: `db-deployment.yaml` and `db-data.yaml` (replaced by the
StatefulSet in 11.4) and `ingress.yaml` (replaced by the Gateway). The Secrets aren't files: they're created
with kubectl.

**Step 2. The API's final Deployment.** Everything from Track 2 in one Pod template, checked against a
Kubernetes 1.37 API server:

```yaml
# k8s/api-deployment.yaml (part 1 of 3)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cafe-api
  namespace: cafe
spec:
  replicas: 3
  selector:
    matchLabels:
      app: cafe-api
  template:
    metadata:
      labels:
        app: cafe-api
        tier: backend
    spec:
      terminationGracePeriodSeconds: 30
      initContainers:
        - name: wait-for-db
          image: postgres:18
          command: ["sh", "-c", "until pg_isready -h cafe-db -U postgres; do sleep 2; done"]
```

```yaml
# k8s/api-deployment.yaml (part 2 of 3)
      containers:
        - name: api
          image: cafe-api:2.1
          ports:
            - name: http
              containerPort: 3000
          envFrom:
            - configMapRef:
                name: cafe-api-config
          env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: cafe-db-credentials
                  key: password
```

```yaml
# k8s/api-deployment.yaml (part 3 of 3)
          resources:
            requests: { cpu: 100m, memory: 128Mi }
            limits: { memory: 256Mi }
          readinessProbe:
            httpGet: { path: /ready, port: http }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /health, port: http }
            failureThreshold: 6
          lifecycle:
            preStop:
              sleep: { seconds: 5 }
```

**Step 3. The website's Deployment** gains a readiness probe and resources too. Its values are starting
points; measure and adjust them (lesson 10.1):

```yaml
# k8s/web-deployment.yaml (part)
          resources:
            requests: { cpu: 50m, memory: 32Mi }
            limits: { memory: 64Mi }
          readinessProbe:
            httpGet: { path: /, port: http }
            periodSeconds: 5
```

**Step 4. Rebuild from scratch, in dependency order.** Start clean with `kubectl delete namespace cafe`
(this deletes the database's data too). Then:

```bash
kubectl apply -f k8s/namespace.yaml -f k8s/limits.yaml -f k8s/quota.yaml
kubectl create secret generic cafe-db-credentials --from-literal=password=<your password> -n cafe
kubectl create secret tls cafe-tls --cert=tls.crt --key=tls.key -n cafe
kubectl apply -f k8s/api-config.yaml -f k8s/db-init.yaml -f k8s/db-migrations.yaml
kubectl apply -f k8s/db-service.yaml -f k8s/db-statefulset.yaml
kubectl wait --for=condition=Ready pod/cafe-db-0 -n cafe --timeout=180s
kubectl apply -f k8s/migrate-002.yaml
kubectl apply -f k8s/
```

The order follows the dependencies from lesson 7.5: the namespace and its rules first, then everything the
database needs, the database itself, the migration once it's ready, and finally the rest, including the
API, the website, the CronJob and the Gateway. The last command reports the objects already created as
`unchanged`.

**Step 5. Open the café** at `https://cafe.localhost` (on Windows and macOS with the mapped port, lesson
13.3). The menu comes from PostgreSQL and includes flat white, added by the migration. Place an order.

**Step 6. Update without failed orders.** In one terminal, send an order every half second through the
Gateway and print only the HTTP status codes (`curl -k -s -o /dev/null -w "%{http_code}\n"`, a POST with
`{"item":"latte"}` to `/api/orders`). In another, replace every API Pod:

```bash
kubectl rollout restart deployment/cafe-api -n cafe
kubectl rollout status deployment/cafe-api -n cafe
```

Watch the codes: every answer should be `201`. That's the combination at work: readiness keeps new Pods
out until they can reach the database, the preStop pause lets traffic move away, and the API's SIGTERM
handler finishes open orders (lessons 9.2 and 9.3). If you see errors, check which of the three is
missing.

## Check your work

- `kubectl get all -n cafe` shows the StatefulSet, the two Deployments, their Services, and the CronJob.
- `kubectl get pvc -n cafe` shows `data-cafe-db-0` as `Bound`; deleting `cafe-db-0` keeps the orders.
- The QoS classes: `Guaranteed` for the database, `Burstable` for the rest (command below).
- `kubectl create job report-now --from=cronjob/cafe-nightly-report -n cafe` reports today's order.
- `kubectl describe quota cafe-quota -n cafe` shows the café's usage within its limits.
- Scaling the database to 0 makes the API Pods unready, not restarted (lesson 9.2).

The QoS check, one Pod per line:

```bash
kubectl get pods -n cafe -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.status.qosClass}{"\n"}{end}'
```

## Recap

- The café is now a namespace of about fifteen files plus two Secrets created by hand.
- Apply in dependency order: namespace and rules, settings and Secrets, database, migration, the rest.
- Storage in a StatefulSet keeps the data; probes, preStop and SIGTERM handling keep updates invisible.
- The Gateway serves the café by name over HTTPS, with a redirect from HTTP.
- Everything except the data can be rebuilt from the folder.

**You now have a production-shaped café on Kubernetes.** Next, Track 3 makes it production-ready: security,
scheduling, scaling, packaging, observability and more, starting with lesson 14.1.
