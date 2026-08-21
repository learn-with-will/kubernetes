---
id: lesson-19
slug: jobs-and-cronjobs
title: "Jobs and CronJobs"
level: advanced
order: 19
duration: 18
tags:
  - jobs
  - cronjobs
  - batch
  - completions
  - parallelism
summary: "Running work that finishes, and work that repeats on a schedule — the Job, which runs Pods to successful completion (with completions, parallelism, and retry controls), and the CronJob, which creates Jobs on a cron schedule for recurring tasks like backups, with a concurrency policy to control overlap."
---

# Learning Objectives

By the end of this lesson you will be able to:

- Explain how a **Job** differs from a **Deployment** (run-to-completion vs. run-forever).
- Use **completions**, **parallelism**, and **backoffLimit** to control a Job.
- Explain why a Job's `restartPolicy` must be **OnFailure** or **Never**.
- Create a **CronJob** with a cron **schedule**.
- Choose a **concurrencyPolicy** to control overlapping runs.

# Why It Matters

Not every workload is a long-running server. Database migrations, report generation, data imports,
nightly backups, and cleanup tasks all **run and then finish**. Deployments are the wrong tool for
these — they would restart the task forever. **Jobs** and **CronJobs** are Kubernetes' built-in way to
run batch and scheduled work correctly, with retries and completion tracking, so you do not bolt on a
separate cron server or babysit one-off Pods.

# Concept Explanation

### Jobs: run to completion

A **Job** creates one or more Pods and ensures a specified number of them **complete successfully**.
Unlike a Deployment (which keeps Pods running forever), a Job is **done** once its Pods finish — and it
retries failed Pods up to a limit.

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: migrate
spec:
  completions: 1        # how many successful completions are required
  parallelism: 1        # how many Pods may run at once
  backoffLimit: 4       # how many retries before the Job is marked Failed
  template:
    spec:
      restartPolicy: OnFailure     # MUST be OnFailure or Never for a Job
      containers:
        - name: migrate
          image: myapp:1.0
          command: ["python", "manage.py", "migrate"]
```

- **`completions`** — how many Pods must succeed for the Job to be complete.
- **`parallelism`** — how many Pods may run **at the same time**.
- **`backoffLimit`** — how many times to **retry** before giving up (marking the Job Failed).
- **`restartPolicy`** — must be **`OnFailure`** or **`Never`**, **never `Always`**. `Always` means
  "keep it running forever", which contradicts the whole point of a Job.

By varying `completions` and `parallelism` you get different patterns: a single task
(`completions: 1`), a fixed batch (`completions: N`), or a parallel work queue (`parallelism: M`).

### CronJobs: Jobs on a schedule

A **CronJob** creates a **Job** on a recurring **schedule**, written in standard cron syntax. It is the
Kubernetes-native replacement for a system crontab.

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly-backup
spec:
  schedule: "0 2 * * *"          # min hour day-of-month month day-of-week → 02:00 daily
  concurrencyPolicy: Forbid      # don't start a run if the previous one is still going
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
            - name: backup
              image: backup-tool:1.0
              command: ["/backup.sh"]
```

Cron fields are `minute hour day-of-month month day-of-week`. `0 2 * * *` means "at 02:00 every day".

Key CronJob controls:

- **`concurrencyPolicy`** — what to do if a new run is due while the previous is still running:
  - **`Allow`** (default) — run them concurrently.
  - **`Forbid`** — skip the new run until the old one finishes.
  - **`Replace`** — cancel the running one and start the new.
- **`successfulJobsHistoryLimit` / `failedJobsHistoryLimit`** — how many finished Jobs to keep for
  inspection.
- **`startingDeadlineSeconds`** — how late a missed run may still start.
- **`suspend`** — pause the schedule without deleting it.

### Jobs and CronJobs work together

A CronJob does not run containers directly — on each tick it **creates a Job**, and that Job runs the
Pods. So a CronJob is "a Job factory on a timer": everything you know about Jobs (completions, retries,
restart policy) applies to the Jobs it spawns.

# Key Terminology

- **Job** — a controller that runs Pods until a set number complete successfully.
- **completions** — how many successful Pod completions the Job needs.
- **parallelism** — how many of the Job's Pods run at once.
- **backoffLimit** — retries allowed before the Job is marked Failed.
- **CronJob** — a controller that creates Jobs on a cron schedule.
- **schedule** — the cron expression (`min hour dom month dow`).
- **concurrencyPolicy** — Allow / Forbid / Replace for overlapping runs.

# Options and Trade-offs

| Decision | Option A | Option B | How to choose |
| -------- | -------- | -------- | ------------- |
| Long-running vs. finishes | Deployment | Job | Job for tasks that run to completion (migrations, batch); Deployment for always-on servers. |
| Run once vs. on a schedule | Job | CronJob | Job for a one-off now; CronJob for recurring work (backups, reports). |
| Overlapping scheduled runs | Allow | Forbid / Replace | Forbid when a run must not overlap itself (e.g. a backup); Replace to always run the latest; Allow when overlap is safe. |
| Failure handling | Low backoffLimit | Higher backoffLimit | Higher tolerates transient failures with retries; too high hides a genuinely broken task. |

# Worked Example

Run a one-off migration, then schedule a nightly backup:

```text
# One-off migration Job:
kubectl apply -f migrate-job.yaml
kubectl get job migrate            → COMPLETIONS 1/1 once the Pod exits 0
   (on failure, the Job retries up to backoffLimit, then is marked Failed)

# Nightly backup CronJob:
kubectl apply -f backup-cronjob.yaml
kubectl get cronjob nightly-backup → shows SCHEDULE and LAST SCHEDULE
# At 02:00 the CronJob creates a Job "nightly-backup-<timestamp>", which runs the backup Pod.
kubectl get jobs                   → the spawned Jobs appear here
```

The Job finished and was marked complete; the CronJob will keep spawning Jobs each night, respecting
`concurrencyPolicy: Forbid` so two backups never overlap.

# Real World Analogy

Think of a **to-do list** versus a **standing service**. A **Deployment** is a shop that stays **open
all day** — always running. A **Job** is a **task on your to-do list**: you do it until it is done, tick
it off, and it stays done (with a few retries if it fails the first time). A **CronJob** is a **recurring
calendar reminder** that *adds that task to your list* at set times — "every night at 2 a.m., run the
backup". The reminder itself does no work; it keeps **creating the task** on schedule, just as a CronJob
keeps **creating Jobs**. And the **concurrencyPolicy** is your rule for when last night's task is not
finished yet: skip tonight's (`Forbid`), do both (`Allow`), or drop the old and start fresh (`Replace`).

# Examples

## Example 1 — Basic: a database migration Job

A migration runs as a Job with `completions: 1`, `restartPolicy: OnFailure`, `backoffLimit: 4`. It runs
once; if it errors, it retries up to four times, then is marked Failed for someone to investigate.

**Why this works:** a Job is built for run-to-completion work with bounded retries — exactly a
migration's shape.

## Example 2 — Real-world: a nightly backup CronJob

A CronJob at `0 2 * * *` with `concurrencyPolicy: Forbid` backs up a database each night. If one night's
backup runs long, the next is skipped rather than piling on.

**Why this works:** the CronJob schedules the work and Forbid prevents overlapping backups from
competing for the same resources.

## Example 3 — Pitfall: restartPolicy Always on a Job

An engineer copies a Deployment's Pod template into a Job, leaving `restartPolicy: Always`. The API
rejects it — a Job's Pods must be able to *finish*, and Always means "run forever".

**Why this bites:** Always contradicts a Job's purpose. Job Pods use `OnFailure` (retry the same Pod)
or `Never` (let the Job controller create a new Pod on failure).

# Common Mistakes

- **Using a Deployment for a run-to-completion task**, so it restarts forever instead of finishing.
- **Setting `restartPolicy: Always`** on a Job — only `OnFailure` or `Never` are valid.
- **Ignoring `concurrencyPolicy`**, letting scheduled runs pile up and overlap.
- **A too-high `backoffLimit`**, masking a task that is genuinely broken behind endless retries.

# Best Practices

- Use a **Job** for one-off/batch work and a **CronJob** for recurring work — not a Deployment.
- Set **`restartPolicy: OnFailure`** (or `Never`) and a sensible **`backoffLimit`**.
- Choose a **`concurrencyPolicy`** deliberately — `Forbid` for tasks that must not overlap.
- Keep some **history** (`successful/failedJobsHistoryLimit`) so you can inspect past runs, and use
  **`suspend`** to pause a schedule safely.

# Summary

- A **Job** runs Pods **to completion** (with `completions`, `parallelism`, `backoffLimit`), unlike a
  Deployment which runs forever.
- A Job's `restartPolicy` must be **OnFailure** or **Never**, never **Always**.
- A **CronJob** **creates Jobs on a cron schedule** (`min hour dom month dow`) for recurring work.
- **`concurrencyPolicy`** (Allow/Forbid/Replace) controls what happens when runs would overlap.
- A CronJob is a **Job factory on a timer** — everything about Jobs applies to the Jobs it spawns.

# Flash Cards

Q: How does a Job differ from a Deployment?
A: A Job runs Pods until a set number complete successfully and then is done; a Deployment keeps Pods running forever. Jobs are for run-to-completion work.

Q: What do completions, parallelism, and backoffLimit control in a Job?
A: completions is how many Pods must succeed, parallelism is how many run at once, and backoffLimit is how many retries are allowed before the Job is marked Failed.

Q: Why must a Job's restartPolicy be OnFailure or Never, not Always?
A: A Job's Pods must be able to finish. Always means "keep running forever", which contradicts run-to-completion; OnFailure retries the same Pod, Never lets the controller make a new one.

Q: What does a CronJob do?
A: It creates a Job on a recurring cron schedule (minute hour day-of-month month day-of-week), so recurring tasks like nightly backups run automatically.

Q: What does concurrencyPolicy control, and what are its values?
A: What happens when a new scheduled run is due while the previous is still running: Allow (run concurrently), Forbid (skip the new one), or Replace (cancel the old and start the new).

Q: What is the relationship between a CronJob and a Job?
A: A CronJob does not run containers directly — on each scheduled tick it creates a Job, which runs the Pods. It is a Job factory on a timer.

# Exercises

### Easy
Write a Job that runs a one-off command with completions 1, backoffLimit 3, and the correct
restartPolicy. State why restartPolicy: Always would be invalid here.

### Medium
Write a CronJob that runs every day at 03:30 with concurrencyPolicy Forbid. Explain what Forbid does if
one run is still going when the next is scheduled.

### Challenging
You need to process 100 items from a queue as fast as safely possible, ensuring all 100 complete.
Decide the completions and parallelism values (and their trade-off), and how backoffLimit should handle
transient item failures.

# Further Reading

- Kubernetes — *Jobs*: <https://kubernetes.io/docs/concepts/workloads/controllers/job/>
- Kubernetes — *CronJob*: <https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/>
- Kubernetes — *Running Automated Tasks with a CronJob*: <https://kubernetes.io/docs/tasks/job/automated-tasks-with-cron-jobs/>
- Kubernetes — *Parallel Processing using Expansions / Work Queues*: <https://kubernetes.io/docs/tasks/job/>
