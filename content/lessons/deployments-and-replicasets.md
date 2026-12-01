---
slug: deployments-and-replicasets
title: "Deployments"
topic: deployment-basics
kind: task
summary: "Keep three copies of the café's API running with a Deployment: the manifest, the ReplicaSet it creates, Pods that come back after a delete, and scaling."
goal: "Write and apply a Deployment, read its status, explain how it uses a ReplicaSet, watch a deleted Pod get replaced, and change the number of copies."
requires: [pods, pod-lifecycle, manifests, labels-and-selectors]
api: ["kind: Deployment", "kubectl get rs", "kubectl scale"]
tags: [deployments, replicasets, self-healing, scaling]
related: [rolling-updates-and-rollbacks, nodes, services]
---
## Why you need it

> **Key idea:** a Pod on its own has **nobody** to bring it back.

So far the café's API has run as a single Pod that you created yourself. Lesson 4.2 showed the
problem: delete that Pod, or lose the node it runs on (lesson 2.2), and it is simply gone. At
lunchtime that means no orders until someone notices and runs `kubectl apply` again.

What the café wants is a promise: "three copies of the API, always". Something in the cluster
should keep checking that promise and fix it when reality drifts. That something is a
**Deployment**.

## Deployments

> **Key idea:** a Deployment describes **how many** copies of which Pod you want.

> **Deployment:** an object that keeps a chosen number of identical Pods running and changes
> them to a new version in a controlled way (lesson 6.2).

Here is the café API's Deployment. It goes in the `k8s/` folder next to the other manifests
(lesson 5.2), in the `cafe` namespace from lesson 5.4:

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
    spec:
      containers:
        - name: api
          image: cafe-api:1.0
          ports:
            - containerPort: 3000
```

- **`replicas: 3`** is the desired state: three Pods.
- **`template`** is a Pod description, the same shape as your Pod manifest from lesson 4.1. Every
  copy is made from it.
- **`selector`** says which Pods belong to this Deployment: those labelled `app: cafe-api`
  (lesson 5.3). The template gives every new Pod that label, so the two must match.

The API server checks that last rule for you. With `app: cafe-web` in the template's labels by
mistake, `kubectl apply` is refused:

```text
The Deployment "cafe-api" is invalid: spec.template.metadata.labels: Invalid value: {"app":"cafe-web"}: `selector` does not match template `labels`
```

## ReplicaSets

> **Key idea:** a Deployment doesn't run Pods itself; it manages a **ReplicaSet**, which does.

> **ReplicaSet:** an object whose only job is to keep a set number of identical Pods running,
> creating and deleting Pods as needed.

When you apply the Deployment, one controller after another does its part:

```sequence
@steps
actor dep: Deployment | cafe-api @primary
actor rs: ReplicaSet | cafe-api-5d8c7b9f6d @neutral
actor pods: Pods | app: cafe-api @amber
note dep: you apply it: replicas 3
= The Deployment is stored. Nothing runs yet.
dep -> rs: create a ReplicaSet for this template, 3 replicas
= The Deployment controller creates a ReplicaSet named after the Deployment plus a hash of the Pod template.
rs -> pods: create 3 Pods
= The ReplicaSet controller creates three Pods; the scheduler and kubelets take it from there (lesson 2.2).
note pods: one Pod is deleted: 2 of 3 left
= Someone deletes a Pod, or its node fails.
rs -> pods: create 1 Pod
= The ReplicaSet sees 2 where it wants 3 and creates a replacement.
```

Why the extra layer? Because of updates. When you change the template, for example to a new
image, the Deployment creates a **second** ReplicaSet. Then it moves Pods from the old one to the
new one bit by bit. Lesson 6.2 shows that rolling update. You never create or edit ReplicaSets
yourself; the Deployment owns them.

The names tell you who made what. The docs describe the ReplicaSet name as always
`[DEPLOYMENT-NAME]-[HASH]`, where the hash is the same as the `pod-template-hash` label the
Deployment adds. Each Pod name then adds a few random characters of its own.

## Try it

You need the `cafe` cluster from lesson 3.1 with `cafe-api:1.0` loaded (lesson 3.3), the `cafe`
namespace (lesson 5.4), and no leftover `cafe-api` Pod from chapter 4.

**Step 1. Apply the Deployment.**

```bash
kubectl apply -f k8s/api-deployment.yaml
kubectl get deployments -n cafe
```

`apply` prints `deployment.apps/cafe-api created`. A few seconds later the list shows something
like this (the age differs):

```text
NAME       READY   UP-TO-DATE   AVAILABLE   AGE
cafe-api   3/3     3            3           18s
```

`READY` is ready copies out of desired copies. `UP-TO-DATE` counts copies already running the
latest template, and `AVAILABLE` those available to users. Right after `apply` you may briefly
see `0/3`.

**Step 2. Look underneath.**

```bash
kubectl get rs -n cafe
kubectl get pods -n cafe --show-labels
```

Something like this, with a different hash and Pod names:

```text
NAME                  DESIRED   CURRENT   READY   AGE
cafe-api-5d8c7b9f6d   3         3         3       18s
```

```text
NAME                        READY   STATUS    RESTARTS   AGE   LABELS
cafe-api-5d8c7b9f6d-7ci7o   1/1     Running   0          18s   app=cafe-api,pod-template-hash=5d8c7b9f6d
cafe-api-5d8c7b9f6d-kzszj   1/1     Running   0          18s   app=cafe-api,pod-template-hash=5d8c7b9f6d
cafe-api-5d8c7b9f6d-qqcnn   1/1     Running   0          18s   app=cafe-api,pod-template-hash=5d8c7b9f6d
```

**Step 3. Delete a Pod.** Use one of your own Pod names:

```bash
kubectl delete pod cafe-api-5d8c7b9f6d-7ci7o -n cafe
kubectl get pods -n cafe
```

kubectl confirms with `pod "cafe-api-5d8c7b9f6d-7ci7o" deleted from cafe namespace`. The list
still has three Pods: one with a new name and a younger age. The ReplicaSet replaced it.

**Step 4. Find the owner.** Pick any Pod and look at its `ownerReferences`:

```bash
kubectl get pod cafe-api-5d8c7b9f6d-kzszj -n cafe -o yaml
```

Under `metadata` you'll find `kind: ReplicaSet` and `name: cafe-api-5d8c7b9f6d` with
`controller: true`. Kubernetes calls this an owner reference: the Pod is a **dependent** of the
ReplicaSet, and the ReplicaSet in turn is owned by the Deployment.

**Step 5. Change the number of copies.** The lasting way is to edit the file: set `replicas: 4`
and run `kubectl apply -f k8s/api-deployment.yaml` again. For a quick test there is also:

```bash
kubectl scale deployment/cafe-api --replicas=5 -n cafe
```

It prints `deployment.apps/cafe-api scaled`. But the file still says 4, and the next `apply`
sets the Deployment back to 4. Keep the file as the truth and use `scale` only for experiments.

## Defaults

> **Key idea:** the API server **fills in** every field you left out.

Your file has a dozen settings, but the stored Deployment has more. `kubectl get deployment
cafe-api -n cafe -o yaml` shows them; trimmed, the API server returns:

```yaml
# kubectl get deployment cafe-api -n cafe -o yaml (part)
spec:
  progressDeadlineSeconds: 600
  replicas: 3
  revisionHistoryLimit: 10
  strategy:
    rollingUpdate:
      maxSurge: 25%
      maxUnavailable: 25%
    type: RollingUpdate
  template:
    spec:
      containers:
      - image: cafe-api:1.0
        imagePullPolicy: IfNotPresent
      restartPolicy: Always
      terminationGracePeriodSeconds: 30
```

You don't need to write these yourself. `strategy` and `revisionHistoryLimit` come back in lesson
6.2, and `terminationGracePeriodSeconds` in lesson 9.3.

## Common mistakes

- **Labels that don't match the selector.** The API server refuses the Deployment, as shown
  above. Copy the selector's labels into the template.
- **Changing the selector later.** It can't be changed: the API server answers `spec.selector:
  ... field is immutable`. Choose it once; to change it, delete and create the Deployment again.
- **Two Deployments with overlapping selectors.** Kubernetes doesn't stop you, and the docs warn
  the controllers "might conflict and behave unexpectedly". Give each app its own `app` label.
- **Editing the ReplicaSet or the Pods.** The Deployment undoes it. Change the Deployment.
- **Scaling with `kubectl scale` and forgetting the file.** The next `apply` resets it.

## Recap

- A Deployment keeps `replicas` copies of its Pod `template` running.
- Its `selector` must match the template's labels and can't be changed afterwards.
- The Deployment manages a ReplicaSet (`[DEPLOYMENT-NAME]-[HASH]`), which creates the Pods.
- Delete a Pod or lose a node, and the ReplicaSet creates a replacement.
- Owner references link each Pod to its ReplicaSet and each ReplicaSet to its Deployment.
- Change the number of copies in the file and `apply`; `kubectl scale` is for quick tests.

**You now know how to keep the café's API running in several copies.** Next, lesson 6.2 changes
those copies to a new version without stopping the API.
