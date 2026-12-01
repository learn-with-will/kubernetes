---
slug: metrics
title: "Metrics"
topic: cluster-observability
kind: concept
summary: "Measure the café and its cluster: the resource metrics API and kubectl top, a full pipeline with Prometheus, the cluster's own /metrics, and traces."
goal: "Use kubectl top, explain what the resource metrics API is for, describe a pipeline that scrapes the café's /metrics, and place traces beside logs."
requires: [horizontal-pod-autoscaler, logs-and-events, services]
api: ["kubectl top", "metrics.k8s.io", "/metrics"]
tags: [metrics, prometheus, monitoring, observability]
related: [logs-and-events, debugging, horizontal-pod-autoscaler]
---
## Why you need it

> **Key idea:** logs tell you **what** happened; metrics tell you **how much**, over time.

Logs answer "why did this order fail?". They don't answer "are lunch orders getting slower this week?" or
"how close is the database to its memory limit?". Those need **metrics**: numbers measured at regular
intervals, such as requests per second, error rates, or memory used.

Kubernetes has two levels of metrics. A small built-in one is enough for autoscaling and quick checks; a full
monitoring system is something you add. This lesson explains both and where the café's own numbers fit.

## The resource metrics API

> **Key idea:** a **minimal** API with CPU and memory, made for autoscaling.

The docs describe the Metrics API as offering "a basic set of metrics to support automatic scaling and similar
use cases": CPU and memory use for nodes and Pods. metrics-server provides it (lesson 16.1). The HPA and VPA
read it, and so does kubectl:

```bash
kubectl top nodes
kubectl top pods -n cafe
kubectl top pods -n cafe --containers
```

`top` shows current CPU (in millicores) and memory per node, Pod or container: handy for comparing real use
with the requests from lesson 10.1.

The docs are explicit about its limits: it "only offers the minimum CPU and memory metrics to enable
automatic scaling". No history, no request rates, no disk or network. For more, they point to a second,
**full metrics pipeline**.

## A full metrics pipeline

> **Key idea:** a monitoring system **scrapes** many endpoints and **keeps** the history.

The docs describe a full metrics pipeline as giving "access to richer metrics", and say that choosing and
integrating one is "outside the scope of Kubernetes documentation" because there are so many options. The most
common building block is **Prometheus**, which the docs mention by name: Kubernetes components themselves emit
metrics "in Prometheus format".

The idea, which the Docker course used with Compose:

1. Programs expose a `/metrics` HTTP endpoint with their current counters and gauges in Prometheus's text
   format.
2. Prometheus **scrapes** those endpoints regularly and stores every value with a timestamp.
3. Dashboards and alerts query that history.

On Kubernetes the endpoints come and go with Pods, so Prometheus asks the API server which Pods and Services
exist, and scrapes each one. A widely used way to set this up is the Prometheus Operator (an operator, lesson
19.2), where a custom resource like a ServiceMonitor says "scrape every Service labelled `app: cafe-api` on
its `http` port". Installing it is typically a Helm chart (lesson 17.2).

## What to measure

> **Key idea:** three sources: **your app**, **the cluster's objects**, and **its components**.

- **The café's API.** The Docker course added a `/metrics` endpoint with request counters, using the
  Prometheus client for Node.js. On Kubernetes, the same endpoint is scraped per Pod, so you can see the whole
  API and each copy.
- **Kubernetes objects.** How many replicas are ready, how often Pods restart, whether a Job failed. These
  come from the API server's view of objects; a commonly used exporter for this is kube-state-metrics.
- **Kubernetes components.** The docs: components emit metrics, "in most cases" on a `/metrics` endpoint, and
  the kubelet also offers `/metrics/cadvisor`, `/metrics/resource` and `/metrics/probes`. The docs also define
  a stability ladder for these metrics, from Alpha (no guarantees) to Stable (guaranteed not to change), so
  alerts built on Stable metrics survive upgrades.

For the café, a handful of numbers tells most of the story: API request rate, error rate and response time;
Pod restarts (lesson 10.4); CPU and memory against requests; database connections and disk use.

## Traces

> **Key idea:** a **trace** follows one request through every service it touches.

A customer's order goes from the Gateway to the website, to the API, to the database. A **trace** records
each step's timing under one id, so you can see where those 800 milliseconds went. Traces need the apps to be
instrumented, commonly with OpenTelemetry, and a tracing backend. Together, logs, metrics and traces are often
called the three pillars of observability; the Docker course introduced them.

> **You might think:** `kubectl top` is the cluster's monitoring.
>
> **Actually:** it shows the current CPU and memory only, from an API built for autoscaling. Monitoring needs a
> full pipeline that keeps history and measures your app.

## Common mistakes

- **No metrics-server.** `kubectl top` fails, and the HPA shows `<unknown>`.
- **Monitoring only CPU and memory.** Users feel errors and slowness first; measure those.
- **Alerts on Alpha metrics.** They can change or vanish in an upgrade.
- **Scraping a Service instead of each Pod.** A scrape through a Service reaches one random Pod (lesson 7.2).

## Recap

- The resource metrics API (metrics-server) gives current CPU and memory for autoscaling and `kubectl top`.
- A full metrics pipeline, commonly Prometheus, scrapes `/metrics` endpoints and keeps history.
- Measure the app (requests, errors, latency), the objects (replicas, restarts) and the components.
- Kubernetes component metrics have stability levels from Alpha to Stable.
- Traces follow single requests across services; with logs and metrics they complete the picture.

**You now know how to measure the café.** Next, lesson 18.3 puts logs, events and metrics to work: debugging.
