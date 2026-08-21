# Kubernetes Learning Portal — Authoring Contract

This document is the contract for writing lessons and quizzes for the Kubernetes course.
Follow it exactly. The goal is a **beginner-friendly, trustworthy** course where every claim is
traceable to a primary source and nothing is invented.

---

## Voice and audience

- Write for a **complete newcomer** who knows a little about running programs and the command line
  but has never used Kubernetes or maybe never used containers. Assume nothing else.
- **Define every term the first time it appears**, in plain language, before you use it. "Pod",
  "control plane", "reconciliation", "manifest", "selector" — all get a one-line definition on first
  use. Never let jargon go unexplained.
- **Exactly one analogy per lesson**, in the `# Real World Analogy` section — a concrete, everyday
  comparison (a shipping port, a thermostat, an apartment building). Keep the rest of the prose
  literal so the analogy stands out and does not mislead.
- Prefer **minimal, runnable** examples: the smallest YAML manifest or `kubectl` command that makes
  the point, not a production-grade blob. A reader should be able to type it into `kubectl` against a
  local cluster (kind, minikube, k3s, Docker Desktop) and see it work.
- Be **honest about limits**. Kubernetes is powerful and complicated; say when something is optional,
  when a default is a footgun, and when "it depends." Never oversell.
- British or American spelling is fine; be consistent within a lesson. Keep sentences short.

## Sources — cite these, invent nothing

Cite **primary sources first**, and never write a claim you cannot back with one. When in doubt,
qualify ("often", "typically", "as of writing") or omit.

1. **Kubernetes documentation** — <https://kubernetes.io/docs/> — the primary source. Use **Concepts**
   for the "what/why", **Tasks** for the "how", and the **Reference** for exact fields and defaults.
2. **Kubernetes Glossary** — <https://kubernetes.io/docs/reference/glossary/> — canonical one-line
   definitions. Match your definitions to it.
3. **kubectl reference** — <https://kubernetes.io/docs/reference/kubectl/> — command and flag names.
4. **Kubernetes API reference** — <https://kubernetes.io/docs/reference/kubernetes-api/> — object
   fields, types, and which `apiVersion` a kind lives under.
5. **Helm documentation** — <https://helm.sh/docs/> — for the Helm lesson only.
6. **CNCF** — <https://www.cncf.io/> — for governance/ecosystem context (Kubernetes is a CNCF project).

The canonical book *Kubernetes Up & Running* (Burns, Beda, Hightower, Villalba — O'Reilly) may be
listed under **Further Reading**, but every factual claim must still trace to the official docs above.

### Versions and "best/fastest" claims

- **Never invent version numbers, dates, benchmarks, or "the fastest/best" claims.** If a fact is
  version-dependent, write "**as of writing**" and describe the stable behaviour, not a release number.
- Stable API groups are safe to state because they have been GA for years: Pods/Services/ConfigMaps/
  Secrets are `v1`; Deployments/ReplicaSets/StatefulSets/DaemonSets are `apps/v1`; Jobs/CronJobs are
  `batch/v1`; Ingress and NetworkPolicy are `networking.k8s.io/v1`; HorizontalPodAutoscaler is
  `autoscaling/v2`. Do not claim an API is "new" or "deprecated" without the docs in hand.

## High-risk facts — get these exactly right

These are the things beginners (and AI) most often get wrong. Double-check each against the docs.

- **Secrets are only base64-encoded, not encrypted, by default.** Anyone who can read the Secret
  object (or etcd) can decode it. Encryption at rest is a separate cluster feature you must enable.
  Never call a Secret "encrypted" without that qualification.
- **A Pod is the smallest deployable unit, not a container.** A Pod runs one or more containers that
  **share a network namespace (one IP, reach each other on `localhost`)** and can share volumes. Most
  Pods run a single container; extra containers are usually **sidecars**.
- **You almost never create Pods or ReplicaSets directly.** A **Deployment** manages a **ReplicaSet**,
  which manages **Pods**. Editing the Deployment is how you roll out changes.
- **`kubectl apply` is declarative; `kubectl create`/`run` are imperative.** Teach `apply` with YAML as
  the default; imperative commands are for quick experiments.
- **Probes do different things.** *Liveness* failing **restarts** the container; *readiness* failing
  **removes the Pod from Service endpoints** (no traffic) without restarting; *startup* protects slow
  starters from the other two. Do not conflate them.
- **Requests vs limits.** *Requests* are used for **scheduling** (finding a node with room); *limits*
  are **enforced at runtime**. Exceeding a **CPU** limit **throttles**; exceeding a **memory** limit
  gets the container **OOMKilled**. QoS classes: **Guaranteed**, **Burstable**, **BestEffort**.
- **Namespaces are not a security or network boundary by default.** They scope names and organise
  objects; Pods in different namespaces can still reach each other unless a **NetworkPolicy** stops
  them. Some objects are **cluster-scoped** (Nodes, PersistentVolumes, Namespaces, ClusterRoles) and
  live in no namespace.
- **The network default is allow-all.** Until a NetworkPolicy *selects* a Pod, all ingress/egress is
  allowed. NetworkPolicies are **additive allow rules** and require a CNI plugin that enforces them.
- **Services give a stable virtual IP and DNS name** in front of a changing set of Pods, selected by
  **labels**. Types: **ClusterIP** (default, in-cluster), **NodePort**, **LoadBalancer**;
  **Ingress** is a separate object (HTTP routing), not a Service type.
- **RBAC pairs a *Role* (namespaced) or *ClusterRole* (cluster-wide) with a *RoleBinding* or
  *ClusterRoleBinding*.** Rules are **allow-only, additive**; there is no deny rule.
- **Storage:** a **PersistentVolumeClaim (PVC)** is a request; a **PersistentVolume (PV)** is the
  actual storage; a **StorageClass** enables **dynamic provisioning**. Access modes are
  **ReadWriteOnce / ReadOnlyMany / ReadWriteMany / ReadWriteOncePod**; RWO is per-node.
- **Kubernetes does not build container images.** You build them (e.g. with Docker/BuildKit) and push
  to a registry; Kubernetes pulls them. Since **v1.24** Kubernetes talks to runtimes through the
  **Container Runtime Interface (CRI)** (containerd, CRI-O); the "dockershim" was removed — this does
  **not** mean Docker-built images stopped working (they are OCI images and still run).
- **`latest` is not a version.** Relying on the `latest` tag makes rollouts non-reproducible; pin a
  real tag or digest.
- **The control plane reconciles desired state.** `etcd` stores the desired state; controllers watch
  and drive actual state toward it. Nothing is "run once" — it is a continuous loop.
- **HorizontalPodAutoscaler needs a metrics source** (e.g. metrics-server) and scales the **number of
  replicas**; the **Vertical**PodAutoscaler changes **requests/limits**; the **Cluster Autoscaler**
  adds/removes **nodes**. Keep the three straight.

## Lesson file rules

- Path: `public/content/<tier>/<slug>.md` where tier ∈ {beginner, intermediate, advanced}.
- Start with YAML **front-matter**, then the H1 sections **in this exact order**:

```text
---
id: lesson-NN            # zero-padded, matches manifest and quiz
slug: the-file-slug      # matches the filename (no .md)
title: "Human Title"
level: beginner|intermediate|advanced
order: N                 # 1–24, global order
duration: NN             # estimated reading minutes (14–24)
tags:                    # EXACTLY 5
  - tag-one
  - tag-two
  - tag-three
  - tag-four
  - tag-five
summary: "One sentence describing the lesson."
---
```

Then, as `#` H1 headings, in order:

1. `# Learning Objectives` — 4–6 bullet outcomes.
2. `# Why It Matters` — motivation in plain terms.
3. `# Concept Explanation` — the core, with `###` subsections.
4. `# Key Terminology` — bulleted **term — definition** list.
5. `# Options and Trade-offs` — a Markdown **table** comparing choices.
6. `# Worked Example` — one small end-to-end example (usually a `text` diagram or a manifest walk).
7. `# Real World Analogy` — the single analogy.
8. `# Examples` — three `##` subsections: `## Example 1 — Basic: …`, `## Example 2 — Real-world: …`,
   `## Example 3 — Pitfall: …`. Each ends with a bold **Why this works / Why this bites** line.
9. `# Common Mistakes` — bulleted.
10. `# Best Practices` — bulleted.
11. `# Summary` — bulleted recap.
12. `# Flash Cards` — **at least 6** cards, each as two plain lines `Q: …` then `A: …`, blank line
    between cards.
13. `# Exercises` — three `###` levels: `### Easy`, `### Medium`, `### Challenging`.
14. `# Further Reading` — links to the official docs pages this lesson used.

### Code fences

Only these languages: **`yaml`**, **`bash`**, **`json`**, and **`text`**. Nothing else (no `dockerfile`,
`go`, `hcl` — describe those in `text` if needed). Manifests are `yaml`; commands are `bash`; API
objects and `-o json` output are `json`; everything else (trees, tables, console output) is `text`.

## Quiz file rules

- Path: `public/quizzes/lesson-NN.json`. Shape: `{ id: "quiz-lesson-NN", lessonId: "lesson-NN",
  title, passingScore: 60, questions: [...] }`.
- **5–6 questions**, covering **all five types across the quiz**: `single-choice`, `multiple-choice`,
  `fill-blank`, `ordering`, `match-pair`.
- Every question has an `explanation`, and **every answer must be traceable to the lesson body** — do
  not test anything the lesson did not teach.
- Schemas by type:
  - `single-choice`: `options: [{id,text}]`, `answer: "id"`.
  - `multiple-choice`: `options: [{id,text}]`, `answer: ["id", …]` (two or more correct).
  - `fill-blank`: `answer: ["accepted", "variants"]` (compared case-insensitively after trim; include
    common synonyms/casings).
  - `ordering`: `items: [{id,text}]`, `answer: ["id", …]` in the correct order.
  - `match-pair`: `pairs: [{left,right}]` (each left matches its right; no separate answer field).

## Validation checklist (run before shipping)

- 24 lessons ↔ 24 quizzes ↔ 24 manifest entries; ids `lesson-01`…`lesson-24`, 8/8/8 by tier.
- Front-matter `slug` matches filename; `order` is unique and matches the manifest; exactly 5 tags.
- All 14 H1 sections present and in order; three `## Example` blocks; ≥6 flash cards.
- Code fences only in {yaml, bash, json, text}.
- Quiz JSON parses; each question validates against its type schema; passingScore 60.
