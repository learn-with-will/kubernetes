---
slug: service-no-endpoints
title: "A Service with no endpoints"
topic: service-networking
kind: troubleshoot
summary: "The website can't reach the café's API through its Service. Follow the docs' checks: the Service, its EndpointSlices, the Pods, and the ports in between."
goal: "Find why a Service doesn't reach its Pods by checking its endpoints, selector, namespace, readiness and targetPort from inside the cluster."
requires: [services, service-discovery, labels-and-selectors]
api: ["kubectl describe service", "kubectl get endpointslices", "kubectl get pods -l"]
tags: [troubleshooting, services, endpointslices, selectors]
related: [services, service-discovery, pod-wont-start]
---
## What you see

The café's website loads, but the menu stays empty. The browser's request to `/api/menu` gets an error
from nginx instead of JSON. A café developer tests the API Service from inside the cluster, the way
lesson 7.1 did:

```bash
kubectl run -it --rm --restart=Never busybox --image=registry.k8s.io/busybox:1.27.2 -n cafe -- wget -qO- http://cafe-api/menu
```

The request fails. Yet `kubectl get pods -n cafe` shows three API Pods, all `Running`. The Service
exists, the Pods exist; something between them is missing.

## Why it happens

> **Key idea:** a Service only reaches Pods its **selector** finds, on the **port** it's told.

A Service connects to nothing by itself. Its selector finds Pods, Kubernetes records them in
EndpointSlices, and kube-proxy forwards to them on `targetPort` (lessons 7.1 and 7.2). A break
anywhere in that chain gives the same symptom. The docs' Service debugging guide walks the chain one
link at a time; here are the checks that find the usual causes.

### Check 1: does the Service have endpoints?

```bash
kubectl describe service cafe-api -n cafe
```

Look at the `Endpoints` line. Here is part of what a Kubernetes 1.37 API server printed for this broken
Service:

```text
Selector:                 app=api
Type:                     ClusterIP
IP Family Policy:         SingleStack
IP Families:              IPv4
IP:                       10.107.255.82
IPs:                      10.107.255.82
Port:                     http  80/TCP
TargetPort:               3000/TCP
Endpoints:                <none>
```

The same from the EndpointSlice side:

```bash
kubectl get endpointslices -n cafe -l kubernetes.io/service-name=cafe-api
```

The docs: "If the `ENDPOINTS` column is `<none>`, you should check that the `spec.selector` field of
your Service actually selects for `metadata.labels` values on your Pods."

### Check 2: does the selector match the labels?

Run the Service's selector as a query:

```bash
kubectl get pods -n cafe -l app=api
kubectl get pods -n cafe --show-labels
```

The first finds nothing; the second shows why: the Pods are labelled `app=cafe-api`, but the Service
selects `app=api`. One word, no error message anywhere: selectors just match nothing (lesson 5.3).

### Check 3: same namespace?

A Service only selects Pods in **its own** namespace. If the Service was applied without `namespace:
cafe` and without `-n cafe`, it went to `default`, where there are no API Pods. `kubectl get service
-A` shows where every Service really is.

### Check 4: are the endpoints ready?

A Pod that isn't ready is listed in the EndpointSlice but doesn't receive traffic. `kubectl get pods`
shows `READY 0/1` for it. Chapter 9 explains readiness; lesson 4.3 covers Pods that never start.

### Check 5: is targetPort right?

If the EndpointSlice lists the Pods but requests still fail, check the ports. The docs ask: "Is the
`targetPort` correct for your Pods?" Here the API listens on 3000. A Service with `targetPort: 80`
forwards to a port where nothing listens. Test a Pod directly, skipping the Service, as the docs do:
take an address from the EndpointSlice and call it on the Pod's port from a throwaway Pod:

```bash
kubectl run -it --rm --restart=Never busybox --image=registry.k8s.io/busybox:1.27.2 -n cafe -- wget -qO- http://10.244.1.5:3000/menu
```

If that works but the Service doesn't, the problem is in the Service's ports, not in the API.

## How to fix it

Fix the manifest, then apply it. Each cause has a one-line fix:

- **Selector doesn't match:** make the Service's `selector` equal to the Pod template's labels in the
  Deployment, `app: cafe-api`. The EndpointSlice fills in within moments; no Pods need restarting.
- **Wrong namespace:** add `namespace: cafe` to the Service's `metadata`, apply, and delete the stray
  copy in `default`.
- **Pods not ready:** fix the Pods first (lesson 4.3, chapter 9).
- **Wrong `targetPort`:** set it to the port the app listens on. Naming the container port in the
  Deployment (`name: http`) and using `targetPort: http` keeps them in step, as in the docs' example.

```yaml
# k8s/api-service.yaml (part)
spec:
  selector:
    app: cafe-api
  ports:
    - name: http
      port: 80
      targetPort: 3000
```

Then check again: `describe service` shows three addresses under `Endpoints`, and the throwaway Pod's
`wget` returns the menu.

> **You might think:** if the Service were wrong, `kubectl apply` would have said so.
>
> **Actually:** a selector that matches no Pods, or a port where nothing listens, is perfectly valid.
> Kubernetes can't know what you meant; only the endpoints show it.

## Recap

- No traffic through a Service: check `Endpoints` in `kubectl describe service` first.
- `<none>` endpoints: the selector doesn't match the Pods' labels, or they're in another namespace.
- Run the selector yourself with `kubectl get pods -l ...` and compare with `--show-labels`.
- Endpoints present but failing: check readiness and `targetPort`; test a Pod directly on its port.
- Fix the manifest and apply; EndpointSlices update by themselves.

**You now know how to find a broken link between a Service and its Pods.** Next, lesson 7.5 puts
chapters 1 to 7 together: the café's API and website running on your cluster.
