---
slug: node-selection
title: "Node selection"
topic: scheduling
kind: concept
summary: "How the scheduler picks a node and how you steer it: nodeSelector, node affinity, taints that repel Pods and tolerations that let them in."
goal: "Explain filtering and scoring, pin the café's database to a labelled node, and reserve that node for it with a taint and a toleration."
requires: [nodes, statefulsets, daemonsets]
api: ["nodeSelector", "nodeAffinity", "kubectl taint"]
tags: [scheduling, affinity, taints, tolerations]
related: [spreading-pods, daemonsets, node-maintenance]
---
## Why you need it

> **Key idea:** by default any node will do; sometimes **one** node must.

The scheduler has placed the café's Pods wherever they fit (lesson 2.2), and for the API that's exactly
right. But suppose `cafe-worker2` has the fast SSD disk. The database should run there, and the website,
which doesn't care about disks, shouldn't fill it up.

Kubernetes gives you two kinds of control: rules on the **Pod** that attract it to certain nodes, and marks
on the **node** that keep unwanted Pods away. This lesson covers both.

## How the scheduler chooses

> **Key idea:** first **filter** out nodes that can't take the Pod, then **score** the rest.

The docs describe two steps. **Filtering** finds the nodes where the Pod can run at all: enough free
CPU and memory for its requests (lesson 10.1), and every rule in this lesson satisfied. **Scoring** ranks
the remaining nodes and picks the best. If filtering leaves no node, the Pod stays `Pending` with a
`FailedScheduling` event (lesson 4.3).

Everything below adds rules to one of those two steps: **hard** rules remove nodes in filtering; **soft**
rules only change the scores.

## nodeSelector

> **Key idea:** match a **label** on the node.

Nodes carry labels like any object. Some come built in, such as `kubernetes.io/hostname`; you add your own
with `kubectl label`:

```bash
kubectl label node cafe-worker2 disk=ssd
kubectl get nodes -L disk
```

On a 1.37 API server the `-L disk` column then showed `ssd` for `cafe-worker2` only. The database's Pod
template asks for it:

```yaml
# k8s/db-statefulset.yaml (part)
    spec:
      nodeSelector:
        disk: ssd
```

The docs call `nodeSelector` "the simplest recommended form of node selection constraint". It's a hard
rule: if no node has the label, the Pod stays `Pending`.

## Node affinity

> **Key idea:** the same idea with **more expressive** rules, hard or soft.

Node affinity matches node labels too, with operators such as `In`, `NotIn` and `Exists`, and comes in two
types, according to the docs:

```text
requiredDuringSchedulingIgnoredDuringExecution
preferredDuringSchedulingIgnoredDuringExecution
```

- **The required type**: the scheduler can't place the Pod unless the rule is met: a hard rule, "like
  `nodeSelector`, but with a more expressive syntax".
- **The preferred type**: the scheduler tries to find a matching node, but places the Pod anyway if there's
  none: a soft rule with a weight.

`IgnoredDuringExecution`, the docs explain, means that if a node's labels change after the Pod was placed,
the Pod keeps running there. For the website, a soft rule fits: prefer nodes **without** the SSD, but run
anywhere if needed.

```yaml
# k8s/web-deployment.yaml (part)
      affinity:
        nodeAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
            - weight: 50
              preference:
                matchExpressions:
                  - key: disk
                    operator: NotIn
                    values: ["ssd"]
```

## Taints and tolerations

> **Key idea:** a taint **repels** Pods; a toleration lets a Pod **ignore** that taint.

Affinity pulls Pods towards nodes. The docs describe taints as "the opposite": they "allow a node to repel
a set of pods". You met one in lesson 12.3: the control-plane taint. To reserve the SSD node for the
database:

```bash
kubectl taint nodes cafe-worker2 dedicated=database:NoSchedule
```

`kubectl describe node cafe-worker2` then shows `Taints: dedicated=database:NoSchedule`. The docs define
three effects:

- **`NoSchedule`**: no new Pods without a matching toleration; Pods already running stay.
- **`PreferNoSchedule`**: a soft version; the scheduler tries to avoid the node.
- **`NoExecute`**: also evicts running Pods that don't tolerate it, immediately or after their
  `tolerationSeconds`.

The database tolerates the taint:

```yaml
# k8s/db-statefulset.yaml (part)
      tolerations:
        - key: dedicated
          operator: Equal
          value: database
          effect: NoSchedule
```

A trailing `-` removes a taint: `kubectl taint nodes cafe-worker2 dedicated=database:NoSchedule-`.

> **You might think:** a toleration sends the Pod to the tainted node.
>
> **Actually:** it only **allows** the Pod there. To reserve a node, combine the taint (keeps others out)
> with a `nodeSelector` or affinity (brings the database in).

## Storage pins Pods too

The café's database has one more constraint you didn't write. kind's `local-path` volumes live on one
node's disk (lesson 11.3), so once `data-cafe-db-0` exists, its Pod can only run on that node. Label and
taint before the database is first created, or plan a dump and restore to move it.

## Common mistakes

- **A `nodeSelector` label that no node has.** The Pod stays `Pending`; check `kubectl get nodes
  --show-labels`.
- **A taint without a toleration on the intended Pods.** They are repelled too.
- **A toleration without a selector.** The Pod may land anywhere, not necessarily on the reserved node.
- **`NoExecute` by accident.** It evicts running Pods straight away.

## Recap

- The scheduler filters out unsuitable nodes, then scores the rest.
- `nodeSelector` requires a node label; node affinity adds operators and soft `preferred` rules.
- `IgnoredDuringExecution`: label changes don't move running Pods.
- Taints repel Pods (`NoSchedule`, `PreferNoSchedule`, `NoExecute`); tolerations let chosen Pods in.
- Reserve a node with a taint plus a selector; local volumes also tie Pods to their node.

**You now know how to steer Pods towards and away from nodes.** Next, lesson 15.2 spreads the café's API
copies so that one node failing can't take them all.
