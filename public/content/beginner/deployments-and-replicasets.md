---
id: lesson-07
slug: deployments-and-replicasets
title: "Deployments and ReplicaSets"
level: beginner
order: 7
duration: 20
tags:
  - deployments
  - replicasets
  - scaling
  - self-healing
  - rollout
summary: "The workload you will use most — the Deployment: how it manages a ReplicaSet, which keeps a desired number of identical Pods running and self-healing; how the selector and Pod template tie them together; how to scale by changing one number; and how a Deployment gives you safe rolling updates and rollbacks."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain the chain **Deployment → ReplicaSet → Pods** and who manages whom.
- Read a **Deployment manifest**: `replicas`, `selector`, and the Pod `template`.
- **Scale** an app by changing one number and watch it self-heal.
- Explain why you edit the **Deployment**, not the ReplicaSet or the Pods.
- Say, at a high level, how a Deployment performs a **rolling update** and a **rollback**.

# Why It Matters

In Lesson 4 you saw that bare Pods do not self-heal. The fix is a **controller**, and the one you will
reach for almost every time is the **Deployment**. It keeps your app running at the size you want,
replaces failed Pods automatically, scales on demand, and rolls out new versions without downtime.
Master the Deployment and you can run real, resilient stateless services.

# Concept Explanation

### The chain: Deployment → ReplicaSet → Pods

Three objects work together:

- A **Pod** runs your container(s) (Lesson 4).
- A **ReplicaSet** is a controller whose one job is to keep a **specified number of identical Pods**
  running. If there are too few, it creates more; too many, it deletes some.
- A **Deployment** manages **ReplicaSets** to give you **declarative updates** — changing versions,
  rolling out safely, and rolling back.

```text
   Deployment  "web"  (you edit this)
        │  manages
        ▼
   ReplicaSet  "web-7d9f"  (keeps N identical Pods)
        │  manages
        ▼
   Pod  web-7d9f-a1   Pod  web-7d9f-b2   Pod  web-7d9f-c3
```

You almost always create a **Deployment**, and let it create the ReplicaSet, which creates the Pods.
You rarely create a ReplicaSet directly, and you never manage the Pods by hand.

### A Deployment manifest

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3                 # desired number of Pods
  selector:
    matchLabels:
      app: web                # which Pods this Deployment owns (must match template labels)
  template:                   # the Pod template — the blueprint for each Pod
    metadata:
      labels:
        app: web              # labels stamped on every Pod it creates
    spec:
      containers:
        - name: web
          image: nginx:1.27
          ports:
            - containerPort: 80
```

Three parts do the work:

- **`replicas`** — how many identical Pods you want.
- **`selector.matchLabels`** — the labels that identify the Pods this Deployment owns. It **must
  match** the template's labels, or the object is rejected.
- **`template`** — a **Pod template**: the exact spec used to stamp out each Pod (it is a Pod
  definition without its own `apiVersion`/`kind`).

### Scaling and self-healing

Because the desired count lives in `replicas`, scaling is one change:

```bash
kubectl apply -f web.yaml                 # create it (3 Pods appear)
kubectl scale deployment web --replicas=5 # or edit replicas in the file and re-apply
kubectl get pods -l app=web               # list the Pods it owns (via their label)
kubectl delete pod web-7d9f-a1            # delete one Pod...
kubectl get pods -l app=web               # ...a replacement appears within seconds
```

Delete a Pod and the ReplicaSet notices "want 5, have 4" and creates a new one — the **self-healing**
control loop from Lesson 1, made concrete.

### Why you edit the Deployment, not the Pods

If you change a Pod by hand, the ReplicaSet does not know about it, and your change is lost the moment
that Pod is replaced. The Deployment (and its `template`) is the **source of truth**: change the
template, and the Deployment rolls the change out to all Pods. Directly editing Pods or ReplicaSets
fights the controller and loses.

### Rolling updates and rollbacks (preview)

When you change the Pod template — for example, bump the image from `nginx:1.27` to `nginx:1.28` — the
Deployment does not kill everything at once. It creates a **new ReplicaSet** and shifts Pods from old
to new **gradually**, keeping the app available. If the new version is bad, you can **roll back** to
the previous ReplicaSet:

```bash
kubectl set image deployment/web web=nginx:1.28   # trigger a rolling update
kubectl rollout status deployment/web             # watch it progress
kubectl rollout undo deployment/web               # roll back to the previous version
```

Lesson 15 covers rolling updates and rollbacks in depth; for now, know that the Deployment is what
makes them safe.

# Key Terminology

- **Deployment** — a controller for stateless apps that manages ReplicaSets and provides updates and
  rollbacks.
- **ReplicaSet** — a controller that keeps a specified number of identical Pods running.
- **replicas** — the desired number of Pods.
- **selector** — the labels identifying which Pods a controller owns.
- **Pod template** — the blueprint (`spec.template`) each Pod is created from.
- **Rolling update** — replacing Pods gradually so the app stays available.
- **Rollback** — returning to a previous known-good version.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| How to run a stateless app | Bare Pod | Deployment | Deployment, always — you get self-healing, scaling, and rolling updates. Bare Pods are for quick tests. |
| Which controller to create | ReplicaSet directly | Deployment | Deployment — it manages ReplicaSets *and* adds updates/rollbacks. Creating ReplicaSets directly is rarely needed. |
| Stateless vs. stateful | Deployment | StatefulSet | Deployment for interchangeable Pods; StatefulSet when each Pod needs a stable identity and storage (Lesson 16). |

# Worked Example

Watch a Deployment keep its promise through a failure and a scale-up:

```text
kubectl apply -f web.yaml            →  Deployment web → ReplicaSet web-7d9f → 3 Pods Running
kubectl delete pod web-7d9f-b2       →  ReplicaSet sees "want 3, have 2" → creates web-7d9f-e5
kubectl scale deploy web --replicas=5 →  ReplicaSet creates 2 more Pods → 5 Running
kubectl set image deploy/web web=nginx:1.28
                                     →  NEW ReplicaSet web-88ca created; Pods shift old→new gradually
kubectl rollout undo deploy/web      →  traffic shifts back to the old ReplicaSet
```

Throughout, you only ever touched the **Deployment**; it drove the ReplicaSets and Pods to match.

# Real World Analogy

A Deployment is like a **shift manager** who must always have a team of a set size on the floor. The
manager does not do the front-line work; they keep the team **staffed at N**. If someone calls in
sick, the manager immediately brings in a replacement (self-healing). If the restaurant gets busy,
they raise the target from 3 to 5 and staff up (scaling). And when it is time to switch to a new menu,
the manager does not send everyone home at once — they **swap staff in gradually** so service never
stops (rolling update), and if the new menu flops, they bring the old team back (rollback). You talk
to the **manager** (the Deployment), never to individual staff (Pods).

# Examples

## Example 1 — Basic: three replicas, self-healed

You deploy `web` with `replicas: 3`. You delete one Pod to test. Within seconds `kubectl get pods`
shows three again — the ReplicaSet created a replacement.

**Why this works:** the ReplicaSet's control loop continuously drives the actual Pod count toward the
desired `replicas`.

## Example 2 — Real-world: scaling for a traffic spike

Ahead of a sale, an on-call engineer runs `kubectl scale deployment web --replicas=10`. Ten Pods now
share the load. After the sale, they scale back to three. No new manifest deploy, no downtime.

**Why this works:** capacity is just the `replicas` number; changing it lets the ReplicaSet add or
remove Pods to match.

## Example 3 — Pitfall: hand-editing a Pod the Deployment owns

An engineer edits a live Pod to add an environment variable, and it works — until the Pod is replaced
during the next rollout and the change vanishes, because the Deployment's template never had it.

**Why this bites:** the Deployment's **template** is the source of truth. Changes made directly to
Pods are not recorded there and are lost when Pods are recreated. Edit the Deployment instead.

# Common Mistakes

- **Running bare Pods** for real apps instead of a Deployment.
- **Editing Pods or ReplicaSets directly** — change the Deployment's template so the change persists.
- **A selector that does not match the template labels** — the manifest is rejected; keep them in sync.
- **Deleting a Deployment expecting the Pods to stay** — deleting the Deployment removes its
  ReplicaSet and Pods.

# Best Practices

- Use a **Deployment** for stateless workloads; let it own the ReplicaSet and Pods.
- Keep the **`selector`** and the **template labels** identical and stable.
- Change the app by editing the **manifest** (image, replicas, env) and `apply` — never by poking Pods.
- Watch rollouts with **`kubectl rollout status`**, and know **`kubectl rollout undo`** for a fast
  rollback.

# Summary

- A **Deployment** manages a **ReplicaSet**, which keeps a desired number of **identical Pods** running
  and **self-healing**.
- The manifest's key parts are **`replicas`**, the **`selector`**, and the **Pod `template`** (which
  must share labels with the selector).
- **Scale** by changing `replicas`; delete a Pod and the ReplicaSet recreates it.
- Always edit the **Deployment**, not the ReplicaSet or Pods — the template is the source of truth.
- The Deployment provides safe **rolling updates** and **rollbacks** (detailed in Lesson 15).

# Flash Cards

Q: What is the relationship between a Deployment, a ReplicaSet, and Pods?
A: A Deployment manages ReplicaSets; a ReplicaSet keeps a set number of identical Pods running. You create the Deployment; it creates the rest.

Q: What does a ReplicaSet do?
A: It keeps a specified number of identical Pods running — creating Pods when there are too few and deleting them when there are too many.

Q: What are the three key parts of a Deployment spec?
A: replicas (how many Pods), selector (which Pods it owns, by label), and template (the Pod blueprint). The selector must match the template's labels.

Q: How do you scale a Deployment, and what happens if you delete one of its Pods?
A: Change the replicas number (kubectl scale or edit and apply). Deleting a Pod makes the ReplicaSet create a replacement to restore the desired count.

Q: Why should you edit the Deployment instead of a Pod it owns?
A: The Deployment's template is the source of truth. Direct changes to a Pod are not recorded there and are lost when the Pod is recreated during a rollout.

Q: At a high level, how does a Deployment update to a new image without downtime?
A: It creates a new ReplicaSet and shifts Pods from the old one to the new one gradually (a rolling update), and can roll back to the previous ReplicaSet if needed.

# Exercises

### Easy
Write a Deployment manifest for an image of your choice with `replicas: 2`. Identify the three fields
that connect the Deployment to its Pods (replicas, selector, template labels) and confirm the selector
matches the template labels.

### Medium
Deploy it, then delete one of its Pods with `kubectl delete pod <name>` and immediately run
`kubectl get pods -l <your-label>` a few times. Describe what you observe and which controller made it
happen.

### Challenging
Explain why creating a ReplicaSet directly is almost never the right choice. What does the Deployment
add on top of a ReplicaSet, and what would you lose by managing ReplicaSets yourself?

# Further Reading

- Kubernetes — *Deployments*: <https://kubernetes.io/docs/concepts/workloads/controllers/deployment/>
- Kubernetes — *ReplicaSet*: <https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/>
- Kubernetes — *Running a Stateless Application Using a Deployment*: <https://kubernetes.io/docs/tasks/run-application/run-stateless-application-deployment/>
- Kubernetes — *Scaling a Deployment*: <https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#scaling-a-deployment>
