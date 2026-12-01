---
slug: project-cafe-on-your-cluster
title: "Project: the café on your cluster"
topic: service-networking
kind: build
summary: "Put Track 1 together: the café's API and website as Deployments with Services in their own namespace, applied from one folder, scaled and updated."
goal: "Write the manifests for the café's API and website, apply them in the right order, open the site through port-forward, and scale, update and roll back."
requires: [services, service-discovery, rolling-updates-and-rollbacks, cafe-images]
api: ["kubectl apply -f k8s/", "kubectl port-forward service/cafe-web", "kubectl rollout undo"]
tags: [project, deployments, services, namespaces]
related: [services, rolling-updates-and-rollbacks, project-whole-cafe]
---
## What you'll build

The Corner Café's ordering website, running on your three-node kind cluster:

- **`cafe-api`**: the order API from lesson 3.3, three copies behind a Deployment, reachable inside the
  cluster as `cafe-api` through a ClusterIP Service.
- **`cafe-web`**: nginx serving the menu page and forwarding `/api/` to `cafe-api`, two copies behind
  a Deployment and its own Service.
- Everything in the **`cafe`** namespace, described by five files in a `k8s/` folder.

When you're done, `http://localhost:8080` shows the café's menu, served by the website and filled in by
the API, and you can change the API's version without the page going down. There's no database yet:
the API keeps its menu in memory. Track 2 adds PostgreSQL.

You need the `cafe` cluster (lesson 3.1) with `cafe-api:1.0`, `cafe-api:1.1` and `cafe-web:1.0`
loaded (lessons 3.3 and 6.2). If you've been experimenting, start clean with `kubectl delete
namespace cafe` (lesson 5.4).

## Steps

**Step 1. The namespace.** Reuse lesson 5.4's file:

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cafe
```

**Step 2. The API's Deployment.** As in lesson 6.1, with two additions: a `tier` label, and a **name**
for the container port, so the Service can refer to it by name:

```yaml
# k8s/api-deployment.yaml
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
      containers:
        - name: api
          image: cafe-api:1.0
          ports:
            - name: http
              containerPort: 3000
```

**Step 3. The API's Service.** `targetPort: http` follows the container port's name, so if the API
ever moves to another port, only the Deployment changes:

```yaml
# k8s/api-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: cafe-api
  namespace: cafe
spec:
  selector:
    app: cafe-api
  ports:
    - name: http
      port: 80
      targetPort: http
```

Port 80 matters: the website's nginx configuration from lesson 3.3 says `proxy_pass
http://cafe-api/;`, which means port 80 of the name `cafe-api`.

**Step 4. The website's Deployment and Service.** The same pattern, with two copies of `cafe-web:1.0`
listening on port 80:

```yaml
# k8s/web-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cafe-web
  namespace: cafe
spec:
  replicas: 2
  selector:
    matchLabels:
      app: cafe-web
  template:
    metadata:
      labels:
        app: cafe-web
        tier: frontend
    spec:
      containers:
        - name: web
          image: cafe-web:1.0
          ports:
            - name: http
              containerPort: 80
```

```yaml
# k8s/web-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: cafe-web
  namespace: cafe
spec:
  selector:
    app: cafe-web
  ports:
    - name: http
      port: 80
      targetPort: http
```

**Step 5. Apply in the right order.** On an empty cluster, `kubectl apply -f k8s/` alone goes wrong.
Tried against a Kubernetes 1.37 API server, it created the namespace and the website, but refused the
API files that came before the namespace:

```text
Error from server (NotFound): error when creating "api-deployment.yaml": namespaces "cafe" not found
```

Running it a second time would create the rest, but by then the website has started before the
`cafe-api` Service exists. nginx looks the name up when it starts, so the website Pods would fail at
first. Apply in the order the parts depend on each other:

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/api-deployment.yaml -f k8s/api-service.yaml
kubectl apply -f k8s/
```

The last line creates the website and reports everything else as `unchanged`.

**Step 6. Open the café.**

```bash
kubectl get deployments,services -n cafe
kubectl port-forward service/cafe-web 8080:80 -n cafe
```

Both Deployments should show all copies ready. Open `http://localhost:8080`: the page lists Latte,
Scone and Tea. The browser asked the website, nginx forwarded `/api/menu` to the `cafe-api` Service,
and one of the API Pods answered.

**Step 7. Scale, update, roll back.** In a second terminal, with the port-forward still running:

- Set `replicas: 5` in `api-deployment.yaml` and apply. `kubectl get pods -n cafe -o wide` shows the
  API Pods spread over `cafe-worker` and `cafe-worker2`.
- Set the image to `cafe-api:1.1` and apply; follow it with `kubectl rollout status deployment/cafe-api
  -n cafe`. Reload the page: Flat white appears.
- Run `kubectl rollout undo deployment/cafe-api -n cafe` and reload: Flat white is gone. Then put
  `cafe-api:1.0` back in the file, so file and cluster agree.

## Check your work

- `kubectl get pods -n cafe -l tier=backend` lists only API Pods; `-l tier=frontend` only website Pods.
- `kubectl describe service cafe-api -n cafe` shows one address under `Endpoints` per API Pod.
- Delete one API Pod: the page keeps working, and a replacement appears (lesson 6.1).
- `kubectl diff -f k8s/` prints nothing: the files and the cluster agree.
- Your `k8s/` folder alone can rebuild the app: delete the namespace, run step 5 again, and everything
  comes back.

## Recap

- Five files describe the café's app: a namespace, two Deployments and two Services.
- Named container ports (`name: http`) let Services use `targetPort: http`.
- The website reaches the API by the Service name `cafe-api` on port 80, inside the namespace.
- Apply in dependency order: the namespace first, the API's Service before the website.
- Scaling, rolling updates and rollbacks work while the site keeps serving.

**You now have the café running on Kubernetes, end to end.** Next, Track 2 makes it a real app: settings
and secrets outside the image, starting with lesson 8.1 on ConfigMaps.
