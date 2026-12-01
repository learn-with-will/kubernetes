---
slug: cronjobs
title: "CronJobs"
topic: more-workloads
kind: task
summary: "Run the café's nightly sales report on a schedule: cron syntax, time zones, what happens when runs overlap or are missed, history limits, and running one now."
goal: "Write a CronJob with a schedule and time zone, choose a concurrency policy, trigger a run by hand, and explain why its Jobs must be idempotent."
requires: [jobs]
api: ["kind: CronJob", "timeZone", "kubectl create job --from=cronjob/"]
tags: [cronjobs, scheduling, batch, reports]
related: [jobs, logs-and-events, rbac]
---
## Why you need it

> **Key idea:** a CronJob creates a **Job** on a **schedule**.

Every evening after closing, the café's manager wants the day's sales: how many lattes, scones and teas
were ordered. That's a short database query, but nobody should have to remember to run it. The Docker
course would have needed a cron daemon somewhere; on Kubernetes, the cluster keeps the schedule.

A **CronJob** creates a Job (lesson 12.1) at fixed times. Everything you know about Jobs still applies;
the CronJob adds when, and what to do when a run is late, missed or still going.

## The schedule

> **Key idea:** five fields: **minute, hour, day of month, month, day of week**.

The schedule uses the classic cron syntax. The docs' example: `0 3 * * 1` runs weekly on Mondays at 3 AM.
For the café:

| Schedule | Runs |
|---|---|
| `30 22 * * *` | every day at 22:30 |
| `0 * * * *` | at the start of every hour (also `@hourly`) |
| `0 0 * * *` | at midnight (also `@daily`) |
| `*/15 9-14 * * 1-5` | every 15 minutes from 9:00 to 14:45, Monday to Friday |

`*` means any value; `*/15` means every 15th; `1-5` is a range.

**Time zones.** Without one, the docs say the schedule is read in the controller manager's local time
zone, which need not be the café's. Since Kubernetes 1.27 the stable `timeZone` field
fixes that, with a time zone name such as `Europe/London`. Writing it inside the schedule doesn't work. A
Kubernetes 1.37 API server refused `CRON_TZ=Europe/London 30 22 * * *` with:

```text
spec.schedule: Invalid value: "CRON_TZ=Europe/London 30 22 * * *": cannot use TZ or CRON_TZ in schedule, use timeZone field instead
```

A misspelled name is caught too: `unknown time zone Europe/Londn`.

## The CronJob

```yaml
# k8s/report-cronjob.yaml (part 1 of 2)
apiVersion: batch/v1
kind: CronJob
metadata:
  name: cafe-nightly-report
  namespace: cafe
spec:
  schedule: "30 22 * * *"
  timeZone: "Europe/London"
  concurrencyPolicy: Forbid
  jobTemplate:
    spec:
      backoffLimit: 2
      template:
        spec:
          restartPolicy: OnFailure
```

`jobTemplate` is a whole Job spec, and inside it the familiar Pod template. The container runs one query
with `psql` and the same settings as the migration Job:

```yaml
# k8s/report-cronjob.yaml (part 2 of 2)
          containers:
            - name: report
              image: postgres:18
              command:
                - psql
                - -c
                - SELECT item, count(*) FROM orders WHERE placed_at >= now() - interval '1 day' GROUP BY item ORDER BY item;
              envFrom:
                - configMapRef:
                    name: cafe-api-config
              env:
                - name: PGPASSWORD
                  valueFrom:
                    secretKeyRef:
                      name: cafe-db-credentials
                      key: password
```

After `kubectl apply`, the 1.37 API server listed it as:

```text
NAME                  SCHEDULE      TIMEZONE        SUSPEND   ACTIVE   LAST SCHEDULE   AGE
cafe-nightly-report   30 22 * * *   Europe/London   False     0        <none>          0s
```

## Overlaps and missed runs

> **Key idea:** decide what happens when a run is **still going** or **was missed**.

**`concurrencyPolicy`**, from the docs:

- **`Allow`** (default): Jobs may run at the same time.
- **`Forbid`**: if the previous run hasn't finished, skip the new one.
- **`Replace`**: cancel the running Job and start the new one.

The report uses `Forbid`: two reports at once would just be duplicates.

**Missed runs.** If the controller couldn't start a Job on time (say, the control plane was down),
`startingDeadlineSeconds` sets how late a start may still happen. Without it there's no deadline. The
docs add a safety rule: if more than 100 schedules were missed, the controller records a
`TooManyMissedTimes` event and starts only the most recent one.

**History.** A CronJob keeps finished Jobs for you to inspect: by default the last **3** successful and
the last **1** failed (`successfulJobsHistoryLimit`, `failedJobsHistoryLimit`); older ones are deleted.

> **You might think:** a CronJob runs exactly once per scheduled time.
>
> **Actually:** the docs say it creates a Job "approximately once" per time; in some situations two Jobs,
> or none, may be created. The Jobs "should be _idempotent_". A report that only reads is safe.

## Try it

**Step 1.** Apply the CronJob and list it with `kubectl get cronjob -n cafe`.

**Step 2. Don't wait until 22:30.** Create a Job from the CronJob's template right now:

```bash
kubectl create job report-now --from=cronjob/cafe-nightly-report -n cafe
kubectl logs job/report-now -n cafe
```

The log is `psql`'s result table: one row per menu item with its count for the last day.

**Step 3. Pause it.** `kubectl patch cronjob cafe-nightly-report -n cafe -p '{"spec":{"suspend":true}}'`
sets `SUSPEND` to `True`: no new Jobs until you set it back. Running Jobs aren't affected.

## Common mistakes

- **Forgetting `timeZone`.** The schedule runs in the controller manager's time zone, whatever that is.
- **`CRON_TZ=` in the schedule.** Refused; use the `timeZone` field.
- **Long runs with the default `Allow`.** If a run takes longer than the interval, runs pile up.
- **Non-idempotent work.** A rare duplicate run must not double-charge or double-count.

## Recap

- A CronJob creates Jobs on a cron schedule: minute, hour, day of month, month, day of week.
- `timeZone` (stable since 1.27) sets the time zone; `CRON_TZ` in the schedule is refused.
- `concurrencyPolicy`: `Allow` (default), `Forbid` or `Replace`.
- History: 3 successful and 1 failed Job kept by default; `suspend` pauses the schedule.
- `kubectl create job --from=cronjob/...` runs it now; Jobs must be safe to run twice.

**You now know how to run the café's work on a schedule.** Next, lesson 12.3 runs one Pod on every node:
the DaemonSet.
