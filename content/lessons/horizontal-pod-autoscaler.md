---
slug: horizontal-pod-autoscaler
title: "Horizontal Pod Autoscaler"
topic: scaling
kind: task
summary: "More API copies at the lunch rush and fewer afterwards, automatically: metrics-server on kind, an autoscaling/v2 HPA, the scaling formula, and slow scale-down."
goal: "Install metrics-server on kind, create an HPA for the café's API, explain the replica formula and the scale-down window, and drive it with a load test."
requires: [requests-and-limits, deployments-and-replicasets, spreading-pods]
api: ["kind: HorizontalPodAutoscaler", "kubectl autoscale", "kubectl top"]
tags: [autoscaling, hpa, metrics, scaling]
related: [vertical-and-cluster-autoscaling, requests-and-limits, metrics]
---
## Why you need it

> **Key idea:** the right number of copies **changes** during the day.

At 9:00 the café's API idles; at 12:15 it's flooded. Three replicas waste resources in the morning and may
not be enough at lunch. Changing `replicas` by hand twice a day isn't a plan.

A **HorizontalPodAutoscaler** (HPA) watches a measurement, typically CPU use, and changes a Deployment's
replicas to keep it near a target. "Horizontal" means more or fewer Pods, as opposed to bigger or smaller
ones (lesson 16.2).

## Metrics first

> **Key idea:** an HPA needs **metrics**, and kind doesn't come with them.

For CPU and memory, the HPA reads the **resource metrics API**, which the docs say is "generally provided
by metrics-server". kind doesn't install it. Its README gives the install, from its latest release (v0.9.1
at the time of writing):

```bash
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

On kind it needs one more flag. metrics-server checks the kubelets' certificates, and the README says they
must be signed by the cluster's certificate authority, "or disable certificate validation by passing
`--kubelet-insecure-tls`", a flag it describes as "for testing purposes only". So, for your local cluster
only:

```bash
kubectl patch deployment metrics-server -n kube-system --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
```

After a minute, `kubectl top pods -n cafe` shows each Pod's current CPU and memory.

## The HPA

> **Key idea:** a target **utilization** relative to the Pods' **requests**.

```yaml
# k8s/api-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: cafe-api
  namespace: cafe
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: cafe-api
  minReplicas: 3
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
```

`averageUtilization: 70` means: keep the API's average CPU use at 70% of its CPU **request** (100m, so about
70m per Pod). The docs are explicit that utilization is computed against the request, and that if containers
"do not have the relevant resource request set", CPU utilization "will not be defined and the autoscaler
will not take any action". That's why chapter 10 came first.

`kubectl autoscale deployment cafe-api --cpu=70% --min=3 --max=10 -n cafe` generates the same object
(kubectl 1.37's flag is `--cpu`). Applied to a 1.37 API server with no metrics available, `kubectl get hpa`
showed:

```text
NAME       REFERENCE             TARGETS              MINPODS   MAXPODS   REPLICAS   AGE
cafe-api   Deployment/cafe-api   cpu: <unknown>/70%   3         10        0          0s
```

`<unknown>` means "no metrics yet". If it stays that way, metrics-server isn't working.

Two cautions: remove `replicas` from the Deployment's file once the HPA manages it, or every `kubectl apply`
resets the count; and keep the HPA's `minReplicas` in line with lesson 15.3's PodDisruptionBudget.

## How it decides

> **Key idea:** **current ÷ target × replicas**, rounded up.

The docs give the formula:

```text
desiredReplicas = ceil[ currentReplicas × currentMetricValue / desiredMetricValue ]
```

With three API Pods averaging 140% of their request against a 70% target, the ratio is 2.0: six replicas.
Details from the docs:

- The controller checks every **15 seconds** by default.
- Ratios within a **tolerance** of 0.1 around 1.0 cause no change, to avoid constant small adjustments.
- Scaling **down** is deliberately slow: a stabilization window, by default **5 minutes**, means the HPA
  uses the highest recommendation of the last five minutes. A short dip in traffic doesn't remove Pods that
  are needed again a minute later.

The `behavior` field changes these per direction, for example a shorter `stabilizationWindowSeconds` for
scale-down, or limits on how many Pods are added per minute.

> **You might think:** the HPA scales on how busy the node is.
>
> **Actually:** it scales on the **Pods'** usage relative to their **requests**. Without requests, there's
> nothing to compare with, and it does nothing.

## Try it

**Step 1.** Install and patch metrics-server as above; wait for `kubectl top pods -n cafe` to show numbers.

**Step 2.** Remove `replicas` from `k8s/api-deployment.yaml`, then apply it and `k8s/api-hpa.yaml`.

**Step 3. The lunch rush.** The docs' walkthrough generates load with a busybox Pod in a loop. For the café,
call the menu, which queries the database:

```bash
kubectl run -i --tty load-generator --rm --image=busybox:1.36 --restart=Never -n cafe -- /bin/sh -c "while sleep 0.01; do wget -q -O- http://cafe-api/menu; done"
```

**Step 4.** In another terminal, `kubectl get hpa cafe-api -n cafe --watch`. The `TARGETS` value rises above
70%, and `REPLICAS` grows. How far depends on your computer; the numbers aren't predictable.

**Step 5.** Stop the load with Ctrl+C. The CPU use drops at once, but the replicas only come down after the
five-minute window.

## Common mistakes

- **No metrics-server.** `TARGETS` stays `<unknown>` and nothing scales.
- **No CPU request.** Utilization isn't defined; the HPA takes no action.
- **`replicas` still in the Deployment file.** Every apply fights the HPA.
- **A `maxReplicas` the cluster can't hold.** New Pods stay `Pending`; that's lesson 16.2's job.

## Recap

- An HPA changes a Deployment's replicas to keep a metric near a target, between `minReplicas` and
  `maxReplicas`.
- CPU and memory come from the resource metrics API, usually metrics-server; on kind it needs
  `--kubelet-insecure-tls`, for testing only.
- Utilization is measured against the Pods' requests; without requests, no scaling.
- `desiredReplicas = ceil(current × currentMetric / target)`, checked every 15 s, with a 0.1 tolerance.
- Scale-down waits a 5-minute stabilization window by default; `behavior` tunes it.

**You now know how to scale the café's API with demand.** Next, lesson 16.2 covers the other ways to scale:
bigger Pods and more nodes.
