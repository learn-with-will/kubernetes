---
slug: jobs
title: "Jobs"
topic: more-workloads
kind: task
summary: "Run work that should finish: the café's database migration as a Job, with retries, a deadline, automatic clean-up, and waiting for it to complete."
goal: "Write a Job for a one-off task, choose its restart policy, limit retries and run time, clean it up automatically, and wait for it to complete."
requires: [statefulsets, configmaps, secrets]
api: ["kind: Job", "backoffLimit", "kubectl wait --for=condition=complete"]
tags: [jobs, batch, migrations, workloads]
related: [cronjobs, init-and-sidecar-containers, deployments-and-replicasets]
---
## Why you need it

> **Key idea:** some work has a **finish line**.

The café wants flat white on the menu in the database too, not only in version 1.1's in-memory list
(lesson 6.2). That's one SQL statement, run once. A Deployment is the wrong tool: it restarts containers
that exit, even successfully, so the SQL would run over and over.

Kubernetes has a workload for work that should end: the **Job**. It runs Pods until a chosen number of
them have **succeeded**, retries failures within limits, and then stops.

## Jobs

> **Key idea:** a Job keeps creating Pods until enough have **completed successfully**.

> **Job:** a workload that runs one or more Pods to completion and retries them if they fail.

The migration itself is a SQL file in a ConfigMap (lesson 8.1), so it is reviewed and versioned like the
café's other files:

```yaml
# k8s/db-migrations.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: cafe-db-migrations
  namespace: cafe
data:
  002-flat-white.sql: |
    INSERT INTO menu VALUES ('flat-white', 'Flat white', 3.60)
      ON CONFLICT (id) DO NOTHING;
```

`ON CONFLICT ... DO NOTHING` makes it safe to run twice. That matters, as you'll see below.

The Job runs `psql` from the `postgres:18` image, with the same database settings and password as the API:

```yaml
# k8s/migrate-002.yaml (part 1 of 2)
apiVersion: batch/v1
kind: Job
metadata:
  name: cafe-migrate-002
  namespace: cafe
spec:
  backoffLimit: 3
  activeDeadlineSeconds: 300
  ttlSecondsAfterFinished: 3600
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: postgres:18
          command: ["psql", "-v", "ON_ERROR_STOP=1", "-f", "/migrations/002-flat-white.sql"]
```

```yaml
# k8s/migrate-002.yaml (part 2 of 2)
          envFrom:
            - configMapRef:
                name: cafe-api-config
          env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: cafe-db-credentials
                  key: password
          volumeMounts:
            - name: migrations
              mountPath: /migrations
      volumes:
        - name: migrations
          configMap:
            name: cafe-db-migrations
```

`psql` reads `PGHOST`, `PGUSER` and `PGDATABASE` from the environment just like the API's `pg` library, and
`-v ON_ERROR_STOP=1` makes it exit with an error when the SQL fails, so the Job sees the failure.

## Restart policy

> **Key idea:** a Job's Pods use **Never** or **OnFailure**, never Always.

A Job's Pod template must say what to do when the container exits. Trying `restartPolicy: Always`, a
Kubernetes 1.37 API server answered: `spec.template.spec.restartPolicy: Required value: valid values:
"OnFailure", "Never"`.

- **`Never`**: a failed container ends its Pod; the Job controller creates a new Pod. Each attempt's logs
  stay in its own Pod.
- **`OnFailure`**: the kubelet restarts the container inside the same Pod (lesson 4.2).

## Retries, deadlines and clean-up

> **Key idea:** limit **how often** and **how long**, and clean up **after**.

The API server filled in the rest for this Job: `completions: 1` and `parallelism: 1` (one Pod must
succeed, one at a time). The three fields in the manifest are from the docs:

- **`backoffLimit`**: how many retries before the Job is marked failed. Default **6**. Failed Pods are
  recreated with an exponential back-off (10s, 20s, 40s, ...) capped at ten minutes.
- **`activeDeadlineSeconds`**: a time limit for the whole Job. When it's reached, running Pods are
  terminated and the Job fails with reason `DeadlineExceeded`. The docs note it "takes precedence over"
  `backoffLimit`.
- **`ttlSecondsAfterFinished`**: delete the finished Job (and its Pods) after this many seconds. The docs
  recommend setting it; without it, finished Jobs stay forever.

For work that can be split, `completions` and `parallelism` above 1 run several Pods, at once if you like.
The docs warn that those Pods must then cope with running concurrently.

> **You might think:** with `completions: 1` and `parallelism: 1`, the program runs exactly once.
>
> **Actually:** the docs warn that even then "the same program may sometimes be started twice". Write
> Job work so that running it twice does no harm, as the migration's `ON CONFLICT` does.

## Try it

**Step 1. Run the migration.**

```bash
kubectl apply -f k8s/db-migrations.yaml -f k8s/migrate-002.yaml
kubectl wait --for=condition=complete job/cafe-migrate-002 -n cafe --timeout=120s
```

`kubectl wait` blocks until the Job has the `Complete` condition, which is handy in scripts. Meanwhile,
`kubectl get jobs -n cafe` shows `COMPLETIONS 0/1`, then `1/1`.

**Step 2. Read what it did.**

```bash
kubectl logs job/cafe-migrate-002 -n cafe
```

`psql` prints `INSERT 0 1`: one row inserted. Reload the café's page: flat white is on the menu, now
from the database.

**Step 3. Run it again, on purpose.** A finished Job doesn't run again on `apply`, because its spec
didn't change. Delete it and apply again: this time `psql` prints `INSERT 0 0`, and nothing breaks.

**Step 4. Watch a failure.** Change the SQL to reference a table that doesn't exist, delete and re-apply
the Job. With `restartPolicy: Never`, `kubectl get pods -n cafe -l job-name=cafe-migrate-002` shows a new
failed Pod per attempt, up to `backoffLimit`; then the Job is marked failed.

## Common mistakes

- **`restartPolicy: Always`.** Refused for Jobs; use `Never` or `OnFailure`.
- **Work that can't run twice.** Jobs can start a Pod twice; make the work idempotent.
- **No `ttlSecondsAfterFinished`.** Finished Jobs and their Pods pile up.
- **Re-applying a finished Job and expecting a re-run.** Delete it first, or give the new run a new name.

## Recap

- A Job runs Pods until `completions` of them succeed; `parallelism` runs several at once.
- Its Pods use `restartPolicy: Never` or `OnFailure`.
- `backoffLimit` (default 6) limits retries; `activeDeadlineSeconds` limits the total time and wins.
- `ttlSecondsAfterFinished` cleans up finished Jobs; `kubectl wait --for=condition=complete` waits for one.
- Job work must be safe to run twice.

**You now know how to run one-off work on the cluster.** Next, lesson 12.2 runs work on a schedule: the
café's nightly sales report.
