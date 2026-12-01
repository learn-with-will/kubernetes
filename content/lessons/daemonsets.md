---
slug: daemonsets
title: "DaemonSets"
topic: more-workloads
kind: task
summary: "Run one copy of a Pod on every node: a node agent for the café's cluster, why it skips the control-plane node, tolerations, and how DaemonSets update."
goal: "Write a DaemonSet that runs on every worker node, explain the control-plane taint and how to tolerate it, and describe how DaemonSets update."
requires: [volumes, deployments-and-replicasets, nodes]
api: ["kind: DaemonSet", "tolerations", "fieldRef: spec.nodeName"]
tags: [daemonsets, nodes, logging, tolerations]
related: [logs-and-events, node-selection, volumes]
---
## Why you need it

> **Key idea:** some work belongs to **each machine**, not to the app.

The café's log files are written on the nodes, wherever its Pods happen to run. To collect them, you need
a collector on every node, and when a node is added, a collector on that one too. A Deployment can't
promise that: it counts copies, not machines.

The docs list exactly these cases as typical uses of a **DaemonSet**: a storage daemon, a log collector or
a monitoring agent on every node. You've already met two without noticing: `kube-proxy` and `kindnet` in
`kube-system` (lesson 3.2) run one Pod per node.

## DaemonSets

> **Key idea:** a DaemonSet keeps **one Pod per node**, following nodes as they come and go.

The docs' definition: a DaemonSet "ensures that all (or some) Nodes run a copy of a Pod". As nodes are
added, Pods are added to them; as nodes are removed, those Pods are cleaned up; deleting the DaemonSet
deletes its Pods. There is no `replicas` field: the number of nodes decides.

The café's example is a small node agent. It reads the node's Pod log folders, read-only, and reports how
many there are, standing in for a real log collector (chapter 18 discusses those):

```yaml
# k8s/node-agent.yaml (part 1 of 2)
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: cafe-node-agent
  namespace: cafe
spec:
  selector:
    matchLabels:
      app: cafe-node-agent
  template:
    metadata:
      labels:
        app: cafe-node-agent
```

```yaml
# k8s/node-agent.yaml (part 2 of 2)
    spec:
      containers:
        - name: agent
          image: busybox:1.36
          command: ["sh", "-c", "while true; do echo \"$NODE_NAME: $(ls /var/log/pods | wc -l) Pod log folders\"; sleep 60; done"]
          env:
            - name: NODE_NAME
              valueFrom:
                fieldRef:
                  fieldPath: spec.nodeName
          volumeMounts:
            - name: pod-logs
              mountPath: /var/log/pods
              readOnly: true
      volumes:
        - name: pod-logs
          hostPath:
            path: /var/log/pods
```

- **`hostPath`, read-only**: the one justified use of the risky volume from lesson 11.1. A node agent must
  see the node's own files, and it must not change them.
- **`fieldRef: spec.nodeName`** puts the name of the Pod's own node into an environment variable. This way
  of passing facts about the Pod to its container is called the **downward API**.

The Pod template's `restartPolicy` must be `Always` (the default): a DaemonSet's Pods are meant to keep
running.

## The control-plane node

> **Key idea:** a **taint** keeps ordinary Pods off the control-plane node.

Applied to the café's cluster, the agent runs on `cafe-worker` and `cafe-worker2`, but not on
`cafe-control-plane`. That node carries a **taint**,
a mark that repels Pods, `node-role.kubernetes.io/control-plane` with the effect `NoSchedule`, so that
apps don't land next to the control plane (lesson 2.1). kind's source shows it removes that taint only on
single-node clusters; the café's three-node cluster keeps it.

A Pod can **tolerate** a taint. The docs' own DaemonSet example does exactly this, with the comment
"these tolerations are to have the daemonset runnable on control plane nodes":

```yaml
# k8s/node-agent.yaml (part)
      tolerations:
        - key: node-role.kubernetes.io/control-plane
          operator: Exists
          effect: NoSchedule
```

Added under the template's `spec`, the agent also runs on `cafe-control-plane`: three Pods for three
nodes. Whether a log collector belongs there is your call; lesson 15.1 explains taints and tolerations in
full.

Kubernetes also adds some tolerations to DaemonSet Pods by itself. The docs list, for example, tolerations
for nodes that are not ready or unreachable, so a DaemonSet's Pods aren't evicted from a struggling node.

## Try it

**Step 1. Apply and look.**

```bash
kubectl apply -f k8s/node-agent.yaml
kubectl get pods -n cafe -l app=cafe-node-agent -o wide
```

Two Pods, one per worker, as the `NODE` column shows.

**Step 2. Read an agent.** `kubectl logs -n cafe -l app=cafe-node-agent` prints each agent's line, starting
with its node's name.

**Step 3. Include the control plane.** Add the toleration above, apply again, and list the Pods: now there
are three. Remove it again if you prefer to keep the control-plane node free.

## Updates

> **Key idea:** DaemonSets roll out **node by node**.

Change the template (a new image, say) and the DaemonSet replaces its Pods. The docs describe two update
strategies: **`RollingUpdate`**, the default, and **`OnDelete`**, where a new Pod is only created after you
delete the old one by hand. With `RollingUpdate`, `maxUnavailable` defaults to 1. A Kubernetes 1.37 API
server filled in the agent's strategy as `maxUnavailable: 1` and `maxSurge: 0`: one node at a time
without its agent, never two agents on one node.

`kubectl rollout status daemonset/cafe-node-agent -n cafe` and `kubectl rollout undo` work as for
Deployments (lesson 6.2).

> **You might think:** a DaemonSet runs on every node, full stop.
>
> **Actually:** it runs on every node its Pods are **allowed** on. Taints, and node selectors (lesson 15.1),
> can exclude nodes.

## Common mistakes

- **Expecting a Pod on the control-plane node.** It's tainted; add the toleration if you really want one.
- **A writable `hostPath`.** An agent that only reads must mount read-only.
- **No resources.** An agent runs on every node, so its requests are multiplied by the number of nodes.
- **Using a DaemonSet to scale an app.** Copies per node aren't copies per load; use a Deployment.

## Recap

- A DaemonSet runs one Pod on every eligible node and follows nodes as they join and leave.
- Typical uses: log collectors, monitoring agents, storage and network helpers.
- Control-plane nodes carry a `NoSchedule` taint; a toleration lets a DaemonSet run there.
- `fieldRef: spec.nodeName` (the downward API) tells a Pod which node it's on.
- Updates are rolling by default, one node at a time (`maxUnavailable: 1`); `OnDelete` is the alternative.

**You now know how to run work on every node.** Next, chapter 13 lets customers in from outside the
cluster, starting with lesson 13.1: Ingress.
