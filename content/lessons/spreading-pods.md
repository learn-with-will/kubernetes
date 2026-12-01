---
slug: spreading-pods
title: "Spreading Pods"
topic: scheduling
kind: task
summary: "Keep the café's API copies apart so one failing node can't take them all: topology spread constraints, Pod anti-affinity, zones, and priority classes."
goal: "Spread the café's API over nodes with a topology spread constraint, compare it with Pod anti-affinity, explain zones, and know what a priority class does."
requires: [node-selection, deployments-and-replicasets, labels-and-selectors]
api: ["topologySpreadConstraints", "podAntiAffinity", "priorityClassName"]
tags: [scheduling, high-availability, topology, affinity]
related: [node-selection, node-maintenance, horizontal-pod-autoscaler]
---
## Why you need it

> **Key idea:** three copies on **one** node are one failure away from zero.

The café runs three API Pods so that losing one doesn't matter. But nothing has said where they go. If the
scheduler happens to put all three on `cafe-worker`, and that node fails at lunchtime, the café has no API
until replacements start elsewhere, and lesson 2.2 showed that can take minutes.

Copies only protect you if they're **apart**. Kubernetes has two tools for that: topology spread
constraints, made for exactly this, and the older Pod anti-affinity.

If you added lesson 15.1's taint to `cafe-worker2`, remove it first; otherwise the API has only one worker
to spread over.

## Topology domains

> **Key idea:** "apart" means in different **domains**: nodes, zones or regions.

A **topology domain** is a group of nodes that can fail together, named by a node label:

- `kubernetes.io/hostname`: each node is its own domain;
- `topology.kubernetes.io/zone`: a zone, such as one data centre of a cloud region.

Your kind cluster has no zones, so the café spreads over nodes. On a managed cluster, nodes in different
zones carry different `topology.kubernetes.io/zone` values, and spreading over zones survives a whole data
centre going down.

## Topology spread constraints

> **Key idea:** limit the **difference** between the most and least loaded domain.

```yaml
# k8s/api-deployment.yaml (part)
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: kubernetes.io/hostname
          whenUnsatisfiable: DoNotSchedule
          labelSelector:
            matchLabels:
              app: cafe-api
```

The fields, from the docs:

- **`labelSelector`**: which Pods are counted: here the API's own.
- **`topologyKey`**: the node label that defines the domains.
- **`maxSkew`**: with `DoNotSchedule`, "the maximum permitted difference between the number of matching
  pods in the target topology and the global minimum". With 1, the counts on the two workers may differ by
  at most one: three Pods end up 2 and 1.
- **`whenUnsatisfiable`**: `DoNotSchedule` (the default) leaves a Pod `Pending` rather than break the rule;
  `ScheduleAnyway` places it anyway, preferring nodes that reduce the skew.

Even without any constraint, the docs say the scheduler acts as if built-in defaults were set: a soft
(`ScheduleAnyway`) spread with `maxSkew: 3` over nodes and `maxSkew: 5` over zones. That's a gentle nudge;
your own constraint makes it a rule.

One limit from the docs: constraints are checked when Pods are **placed**. "There's no guarantee that the
constraints remain satisfied when Pods are removed": scaling down can leave the rest unevenly spread.

## Pod anti-affinity

> **Key idea:** anti-affinity says "**not** next to Pods like these".

The older tool, inter-Pod anti-affinity, expresses the same wish differently:

```yaml
# k8s/api-deployment.yaml (part)
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
            - weight: 100
              podAffinityTerm:
                topologyKey: kubernetes.io/hostname
                labelSelector:
                  matchLabels:
                    app: cafe-api
```

"Prefer nodes that don't already run a café API Pod." The `required` version is stricter: never two on one
node. On the café's two workers, a required rule with three replicas leaves the third Pod `Pending` forever,
and blocks rolling updates that need an extra Pod. Topology spread with `maxSkew` copes with "more Pods than
nodes" better, which is why it's the usual choice for spreading.

## Priority classes

> **Key idea:** when there's no room, **priority** decides who yields.

Spreading helps survive failures; priority helps when the cluster is full. The docs: a Pod's priority
"indicates the importance of a Pod relative to other Pods", and if a Pod can't be scheduled, the scheduler
"tries to preempt (evict) lower priority Pods". A **PriorityClass** names a priority value, and Pods choose
one with `priorityClassName`.

A 1.37 API server listed two built-in classes, `system-cluster-critical` and `system-node-critical`, with
values in the two billions, for Kubernetes's own components. The café could give its database a higher class
than its nightly report. The docs add a warning: in a cluster where not every user is trusted, someone could
create high-priority Pods that push others out, so limit who may use high classes (ResourceQuota can do it).

## Try it

**Step 1.** Add the topology spread constraint to the API's Deployment and apply it. The rolling update
places the new Pods by the rule.

**Step 2.** `kubectl get pods -n cafe -l app=cafe-api -o wide`: two Pods on one worker, one on the other.

**Step 3.** Scale to 4: the fourth goes to the node with fewer API Pods, making it 2 and 2.

**Step 4.** Replace the constraint with a `required` Pod anti-affinity rule and scale to 3. The third Pod
stays `Pending`, and its `FailedScheduling` event explains why. Undo that change.

> **You might think:** more replicas automatically means more availability.
>
> **Actually:** only if they run on different nodes, or zones. Spread them on purpose.

## Common mistakes

- **No spreading rule.** Copies can pile onto one node; the defaults are only a soft preference.
- **Required anti-affinity with more replicas than nodes.** Extra Pods stay `Pending`, and rollouts stall.
- **A `labelSelector` that doesn't match the Pods.** Nothing is counted, so nothing is spread.
- **Expecting rebalancing after scale-down.** Constraints are only checked when Pods are placed.

## Recap

- Spread copies over topology domains: nodes (`kubernetes.io/hostname`) or zones
  (`topology.kubernetes.io/zone`).
- Topology spread constraints limit the skew between domains; `DoNotSchedule` is hard, `ScheduleAnyway` soft.
- Pod anti-affinity keeps Pods away from similar Pods; its required form can't place more Pods than domains.
- The scheduler has soft built-in spreading defaults; your own constraint makes spreading a rule.
- Priority classes decide which Pods are preempted when there is no room.

**You now know how to keep the café's copies apart.** Next, lesson 15.3 takes a node out for maintenance
without taking the café down.
