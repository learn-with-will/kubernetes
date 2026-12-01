# Kubernetes Course: Authoring Contract (guided format)

Every lesson and quiz question in this course follows this contract. Facts below were checked on
**2026-12-01** against the official documentation for **Kubernetes 1.37** (latest patch 1.37.3), **kind
0.33.0**, **cloud-provider-kind** (source on main; latest release 0.12.0), **Gateway API 1.7.0**, **Helm
4.3.1**, **Kustomize 5.8.1** (in kubectl 1.37) and **metrics-server 0.9.1**. Re-check a fact before editing a
lesson that states it, and update the date here.

## Audience and format

- Beginners who can use a terminal and have seen containers (the portal's Docker course). Every term is
  explained the first time it appears; a term taught later gets a pointer to its lesson.
- Guided format of the shared course shell: `content/topics.json` (chapters with `track`), one Markdown file
  per lesson, `content/glossary.json`, `quiz/questions.json` (at least 8 per chapter), `content/legacy.json`
  (the 24 lessons of the old React app, ids `lesson-01` … `lesson-24`, progress key
  `kubernetes-learning-progress`).
- **Generated files** come from `revamp/outline.json`, `revamp/quiz/<chapter>.json` and
  `revamp/glossary/<chapter>.json`; run `python revamp/build.py` after editing them. The script checks that
  every old lesson is mapped.
- Front matter: `slug`, `title` (a noun), `topic`, `kind` (`concept`, `task`, `build`, `troubleshoot`),
  `summary` and `goal` (≤160 characters), `requires` (≤4), `api` (≤3 items, ≤40 characters, no commas inside
  an item), `tags`, `related`.
- Sections: concept = `## Why you need it` … noun headings … `## Common mistakes` … `## Recap`; task adds
  `## Try it`; build = `What you'll build / Steps / Check your work / Recap` with `**Step N.**` lines;
  troubleshoot = `What you see / Why it happens / How to fix it / Recap` (use `###` inside).
- 900–1200 words. Each section opens with `> **Key idea:** … **bold word** …`; myths as
  `> **You might think:**` / `> **Actually:**`; close with "**You now know …** Next, lesson X …".
- Code blocks ≤25 lines; the first line names the file (`# k8s/api-deployment.yaml (part 1 of 2)`) and becomes
  a file tab (`Dockerfile` needs course-shell with the extension-less file-tab change). Languages: yaml, bash,
  powershell, json, docker, javascript, html, nginx, text.
- At 375 px: tables of ≤3 short columns; no long unbreakable inline code (move commands and long field names
  into code blocks); sequence diagrams ≤3 actors, no self-arrows (use `note`).
- Glossary terms must be specific: generic words ("template", "service", "job", "operator", "status") flood
  the validator's forward-mention notes and mislink text. Use names like "Helm template" or "Kubernetes Job".

## Running example

**Corner Café's ordering app** on a kind cluster named `cafe` (one control-plane node, `cafe-worker`,
`cafe-worker2`), namespace `cafe`:

- `cafe-web` (nginx 1.30 serving the menu page, `proxy_pass http://cafe-api/` for `/api/`), images
  `cafe-web:1.0` and `1.1`;
- `cafe-api` (Node.js, port 3000): `1.0` in-memory menu (`/menu`, `/health`), `1.1` adds flat white, `2.0`
  uses PostgreSQL through `pg` (`PGHOST`, `PGUSER`, `PGDATABASE` from ConfigMap `cafe-api-config`,
  `PGPASSWORD` from Secret `cafe-db-credentials`), `2.1` adds `/ready` (`SELECT 1`);
- `cafe-db`: `postgres:18`, StatefulSet with headless Service, claim `data-cafe-db-0` mounted at
  `/var/lib/postgresql`, init script from ConfigMap `cafe-db-init`;
- Job `cafe-migrate-002`, CronJob `cafe-nightly-report` (Europe/London, 22:30), Gateway `cafe-gateway` on
  `cafe.localhost` with TLS Secret `cafe-tls`.

## Verification contract

No container engine was available on the authoring machine. Instead:

- **A real API server**: kube-apiserver and etcd 1.37 (the envtest build from kubernetes-sigs/controller-tools)
  ran locally with RBAC. Every manifest was applied or server-dry-run against it, with Gateway API 1.7.0 CRDs
  installed. Field errors, defaults, Pod Security warnings, RBAC answers, admission policies, CRD validation
  and kubectl table columns quoted in lessons are real. The lab has no controllers, scheduler or nodes:
  ResourceQuota enforcement, endpoints, rollouts and Pods running are **not** observable there.
- **Runtime behaviour** (scheduling, probes, rollouts, autoscaling, DNS, network-policy enforcement) needs a
  sentence in the docs. Output appears only where the docs show it, introduced as "something like this".
- **Tools run locally**: kubectl 1.37.3 (Kustomize builds, `--dry-run=client`, help texts), Helm 4.3.1
  (`create`, `lint`, `template`), Node.js for the café's API code.
- **Third-party behaviour** (kind, cloud-provider-kind) is checked in their docs and source code.

## Where volatile facts live

| Fact | Lessons |
|---|---|
| Supported releases 1.35–1.37, patches, end-of-life dates, ~14 months support | 20.2 |
| Feature stability: dockershim removed 1.24, PSP removed 1.25, ephemeral containers 1.25, CronJob timeZone 1.27, ValidatingAdmissionPolicy 1.30, native sidecars 1.33, in-place resize 1.35, Endpoints deprecated 1.33, ipvs deprecated 1.35 | 1.3, 7.1, 7.2, 10.1, 11.2, 12.2, 14.3, 14.5, 18.3 |
| kind 0.33 defaults: node names, `kind-cafe` context, iptables proxy mode, `standard` StorageClass, control-plane taint kept on multi-node clusters, network policy support since 0.24, containerd image-store load issue | 3.1, 3.3, 7.2, 11.3, 12.3, 14.4 |
| cloud-provider-kind: admin rights on Windows, `kindccm-` port mapping, Gateway CRDs and class, no URLRewrite | 7.3, 13.2, 13.3 |
| Ingress frozen, Ingress NGINX retired (March 2026) | 13.1 |
| Gateway API release (1.7.0) and Standard channel kinds | 13.2 |
| kubectl 1.37 output: delete message names the namespace, `autoscale --cpu`, debug profiles | 4.1, 6.1, 16.1, 18.3 |
| metrics-server 0.9.1, `--kubelet-insecure-tls`, chart 3.14.0 | 16.1, 17.2 |
| VPA update modes (InPlaceOrRecreate, InPlace alpha in VPA 1.7.0, Auto deprecated in 1.4.0) | 16.2 |
| Helm 4 changes (server-side apply, renamed flags, plugins) | 17.2 |
| Kustomize 5.8.1 (`commonLabels` deprecated) | 17.1 |
| Image tags: node 26 slim, nginx 1.30, postgres 18, busybox 1.36 | 3.3, 8.2, 11.4, 12.1 |
