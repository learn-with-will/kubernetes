---
slug: services
title: "Services"
topic: service-networking
kind: task
summary: "Give the café's API one stable name and address in front of its changing Pods: the Service manifest, port and targetPort, EndpointSlices, and testing it."
goal: "Explain why Pods need a Service, write a ClusterIP Service for the API, map port to targetPort, check its EndpointSlices, and call it from inside the cluster."
requires: [deployments-and-replicasets, labels-and-selectors, namespaces]
api: ["kind: Service", "targetPort", "kubectl get endpointslices"]
tags: [services, clusterip, endpointslices, networking]
related: [service-discovery, service-types, service-no-endpoints]
---
## Why you need it

> **Key idea:** Pods come and go; their **addresses** go with them.

Every Pod gets its own IP address (lesson 4.1). The café's API now runs as three Pods behind a
Deployment, so there are three addresses, and they change: a rolling update (lesson 6.2) replaces
every Pod, and each replacement gets a new address. The website can't keep a list of API addresses
up to date by itself, and it shouldn't have to care which of the three copies answers.

The docs describe exactly this case: the copies are interchangeable, the set of Pods changes, and the
clients "should not need to be aware of that". A **Service** gives the group one name and one address
that stay the same.

## Services

> **Key idea:** a Service is a **stable front door** for a group of Pods, chosen by labels.

> **Service:** an object that exposes a group of Pods over the network under one stable IP address
> and name. Its label selector decides which Pods belong to it.

Here is the café API's Service, in the `cafe` namespace next to the Deployment from chapter 6:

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
      targetPort: 3000
```

- **`selector: app: cafe-api`** picks every Pod with that label, which is every Pod the Deployment
  creates (lesson 5.3).
- **`port: 80`** is the port the Service listens on.
- **`targetPort: 3000`** is the port on the Pods where the API listens. If you leave it out, the docs
  say it defaults to the same value as `port`.
- **`name: http`** names the port; names become useful once a Service has more than one.

There is no `type`, so the Service gets the default type, **ClusterIP**: an address reachable only
from inside the cluster. Lesson 7.3 covers the other types.

## Cluster IP

> **Key idea:** the Service's address comes from the **API server**, not from any Pod.

When you create the Service, Kubernetes assigns it an IP address from a range set aside for Services:
the **cluster IP**. A Kubernetes 1.37 API server answered `kubectl get service -n cafe` like this:

```text
NAME       TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)   AGE
cafe-api   ClusterIP   10.101.190.148   <none>        80/TCP    1s
```

Your address will be different. It doesn't belong to any machine or Pod; it is a virtual address that
the nodes know how to forward (lesson 7.2). It stays the same for the Service's whole life, however
often the Pods behind it change.

## EndpointSlices

> **Key idea:** Kubernetes keeps the list of **matching Pods** up to date for you.

The docs explain that a control loop "continuously scans for Pods that match its selector" and stores
the result in **EndpointSlice** objects: the current addresses and ports of the Pods behind the
Service. When a Pod is added, removed or becomes unready, the slice changes; the Service's address
doesn't.

```bash
kubectl get endpointslices -n cafe -l kubernetes.io/service-name=cafe-api
```

Something like this, with your own Pod addresses:

```text
NAME             ADDRESSTYPE   PORTS   ENDPOINTS
cafe-api-ytpni   IPv4          3000    10.244.1.5,10.244.2.6,10.244.1.7
```

Three Pods, port 3000: the Service is connected. You may also see an older object type, Endpoints;
the docs mark it deprecated since 1.33 in favour of EndpointSlices.

## Try it

You need the Deployment from lesson 6.2 running in `cafe`.

**Step 1. Create the Service.**

```bash
kubectl apply -f k8s/api-service.yaml
kubectl get service -n cafe
kubectl describe service cafe-api -n cafe
```

`describe` shows the `Selector`, the `IP`, `Port: http 80/TCP`, `TargetPort: 3000/TCP` and the
`Endpoints`: your three Pod addresses.

**Step 2. Call it from inside the cluster.** The cluster IP isn't reachable from your computer, so
start a throwaway Pod in the cluster, as the docs' Service debugging guide does, and ask for the
menu from there:

```bash
kubectl run -it --rm --restart=Never busybox --image=registry.k8s.io/busybox:1.27.2 -n cafe -- wget -qO- http://cafe-api/menu
```

- `-it` attaches your terminal; `--rm` deletes the Pod when the command ends;
  `--restart=Never` makes it a plain Pod.
- `http://cafe-api/menu` uses the Service's **name**: lesson 7.2 explains how that name resolves.

The menu JSON comes back. Run it a few times; any of the three Pods may answer.

**Step 3. Reach it from your computer, for testing.** `port-forward` works with Services too:

```bash
kubectl port-forward service/cafe-api 8080:80 -n cafe
```

Then `curl http://localhost:8080/menu` in a second terminal. Note that `port-forward` picks **one**
Pod behind the Service and sticks to it; it's a testing tool, not a way to spread traffic.

**Step 4. Watch it follow the Pods.** Delete one API Pod and list the EndpointSlice again: the
deleted Pod's address disappears and the replacement's appears. The cluster IP stays the same.

> **You might think:** a Service is a program running somewhere, like a small load balancer.
>
> **Actually:** a Service is just an object: a name, a virtual IP and a selector. The forwarding is
> done by rules on every node (lesson 7.2), so there is no single box to fail.

## Common mistakes

- **Selector and labels don't match.** The Service exists but has no endpoints. Lesson 7.4 is about
  exactly this.
- **Mixing up `port` and `targetPort`.** Clients use `port`; `targetPort` must be the port the app
  listens on inside the Pod.
- **Testing the cluster IP from your laptop.** It only works inside the cluster. Use a throwaway Pod
  or `port-forward`.
- **Expecting `port-forward` to load-balance.** It connects to a single Pod.

## Recap

- Pod addresses change; a Service gives a group of Pods one stable name and address.
- Its selector picks the Pods; `port` is where it listens, `targetPort` is where the Pods listen.
- The default type, ClusterIP, gets a virtual address reachable only inside the cluster.
- EndpointSlices list the current Pods behind a Service and are updated automatically.
- Test from inside with a throwaway Pod, or from your computer with `port-forward`.

**You now know how to give the café's API a stable address.** Next, lesson 7.2 explains how the name
`cafe-api` turns into that address and how traffic reaches a Pod.
