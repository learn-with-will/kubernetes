---
slug: probe-design
title: "Probe design"
topic: health-checks
kind: task
summary: "Probes for the café: a readiness route that checks the database, a liveness route that doesn't, a probe for PostgreSQL, and a database outage drill."
goal: "Add readiness and liveness probes to the café's API and database, explain why liveness must not depend on the database, and watch both probes during an outage."
requires: [probes, secrets]
api: ["httpGet", "exec", "failureThreshold"]
tags: [probes, health-checks, readiness, liveness, design]
related: [probes, pod-termination, container-keeps-restarting]
---
## Why you need it

> **Key idea:** a probe that checks the **wrong thing** makes outages worse.

Lesson 9.1 explained what each probe does. Choosing what each one checks is where teams go wrong. A
liveness probe that calls the database looks thorough, until the database has a two-minute hiccup at
lunch: every API Pod fails its liveness probe, every API container is restarted, and the café's API is
down even after the database is back, busy restarting.

The docs warn about exactly this: incorrect liveness probes "can lead to cascading failures". This
lesson designs the café's probes so that a database problem means "not ready", never "restart".

## Two routes

> **Key idea:** liveness checks the **app**; readiness checks the app **and what it needs**.

The docs describe the pattern for an app with a strict dependency on a back-end service: the liveness
probe passes when the app itself is healthy, and the readiness probe "additionally checks that each
required back-end service is available". That avoids sending traffic to Pods "that can only respond
with error messages".

The café's API already has `/health`, which answers `ok` without touching the database. Version 2.1
adds `/ready`, which asks PostgreSQL a trivial question first. In `server.js`, next to the `/health`
route:

```javascript
// cafe-api/server.js (part)
    if (req.method === "GET" && req.url === "/ready") {
      await pool.query("SELECT 1");
      res.writeHead(200, { "content-type": "text/plain" });
      return res.end("ready");
    }
```

If the query fails, the server's existing error handling answers 500. Run with Node and no database
reachable, the two routes answered:

| Route | With the database down |
|---|---|
| `/health` | 200 `ok` |
| `/ready` | 500 |

That is exactly the split the probes need.

## The API's probes

> **Key idea:** readiness reacts **fast**; liveness waits **longer**.

In the API's Deployment, under the container:

```yaml
# k8s/api-deployment.yaml (part)
          readinessProbe:
            httpGet:
              path: /ready
              port: http
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /health
              port: http
            failureThreshold: 6
```

- **Readiness** every 5 seconds, so a Pod that loses the database stops getting traffic within about
  15 seconds (3 failures), and comes back as soon as one check succeeds.
- **Liveness** on `/health`, with `failureThreshold: 6`: about a minute of silence before a restart.
  The docs mention a related common pattern, a liveness probe with a higher `failureThreshold` than
  readiness, so a Pod is seen as not ready for a while before it is killed.
- `port: http` uses the container port's name from lesson 7.5.

The API starts in well under the default timing, so it needs no startup probe. A slow starter, such as
a program that loads a large file first, would get one (lesson 9.1).

## The database's probe

> **Key idea:** use the **tool the database provides**.

PostgreSQL ships `pg_isready`, which the Docker course used as its health check. Here it runs as an
`exec` probe in the database's container:

```yaml
# k8s/db-deployment.yaml (part)
          readinessProbe:
            exec:
              command: ["pg_isready", "-U", "postgres", "-d", "cafe"]
            periodSeconds: 5
```

While PostgreSQL is still starting (or running its first-start script), `cafe-db` has no ready
endpoint, so the API's `/ready` keeps failing and the API Pods stay out of their Service too. Readiness
flows through the whole chain.

## Try it

**Step 1. Build and roll out 2.1.**

```bash
docker build -t cafe-api:2.1 cafe-api
kind load docker-image cafe-api:2.1 --name cafe
kubectl apply -f k8s/api-deployment.yaml -f k8s/db-deployment.yaml
kubectl rollout status deployment/cafe-api -n cafe
```

The rollout now waits for each new Pod's `/ready` to succeed before removing an old one: lesson 6.2's
"ready" finally means something.

**Step 2. Simulate a database outage.**

```bash
kubectl scale deployment/cafe-db --replicas=0 -n cafe
kubectl get pods -n cafe -l app=cafe-api --watch
```

Within seconds the API Pods show `READY 0/1`, but their `RESTARTS` stay at 0: liveness still passes.
`kubectl describe pod` on one of them shows `Unhealthy` events for the readiness probe. The menu page
fails, which is honest: there is no database.

**Step 3. End the outage.**

```bash
kubectl scale deployment/cafe-db --replicas=1 -n cafe
```

When the database is ready, the API Pods turn `1/1` again without a single restart. (The menu comes
back empty-handed once more, because the database still has no storage: chapter 11.)

> **You might think:** the more a liveness probe checks, the safer.
>
> **Actually:** a liveness probe that checks dependencies restarts healthy containers whenever a
> dependency fails. Keep liveness about the process itself.

## Common mistakes

- **Liveness on `/ready`.** A database outage restarts every API container. Use `/health`.
- **No readiness probe.** Pods get traffic before they can serve, and during database trouble.
- **The same thresholds for both.** Readiness should react quickly; liveness should be patient.
- **`successThreshold` above 1 on liveness.** The API server refuses it: `successThreshold: Invalid
  value: 2: must be 1`.

## Recap

- Liveness checks only the app (`/health`); readiness also checks its dependencies (`/ready`).
- A database outage then makes the API Pods unready, not restarted, and they recover by themselves.
- Readiness reacts fast (`periodSeconds: 5`); liveness waits longer (`failureThreshold: 6`).
- Databases get a probe that uses their own tool, such as `pg_isready`.
- Rolling updates now wait for real readiness.

**You now know how to design probes that help instead of hurt.** Next, lesson 9.3 looks at the other
end of a Pod's life: how it stops without dropping orders.
