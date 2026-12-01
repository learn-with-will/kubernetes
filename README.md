# Kubernetes

A self-paced, content-only Kubernetes course built on the shared
[course-shell](https://github.com/learn-with-will/course-shell) in its **guided** format: three tracks,
21 chapters and 64 lessons in a fixed order, from "why does one server stop being enough?" to a secured,
autoscaled, Kustomize-managed app on your own cluster. One running example, Corner Café's ordering app
(an nginx website, a Node.js API and PostgreSQL, continued from the Docker course), grows through the
course on a three-node [kind](https://kind.sigs.k8s.io/) cluster. Facts are checked against the official
documentation as of **Kubernetes 1.37** (kind 0.33, Gateway API 1.7, Helm 4.3).

**Live:** <https://learn-with-will.github.io/kubernetes/>

## Tracks

| Track | Chapters | Lessons |
|---|---|---|
| Foundations (beginner) | 1–7: Kubernetes, architecture, your first cluster, Pods, manifests, Deployments, Services | 22 |
| Running real apps (intermediate) | 8–13: configuration, health checks, resources, storage, workloads, traffic from outside | 20 |
| Kubernetes in production (advanced) | 14–21: security, scheduling, autoscaling, packaging and delivery, observability, extending Kubernetes, cluster operations, final project | 22 |

## Course layout

```text
course.json                    course metadata, tracks, lesson kinds, brand, home page copy
content/topics.json            the 21 chapters, in order, with their lessons (generated)
content/lessons/*.md           one lesson per file
content/legacy.json            the 24 lessons of the old React app → the new lessons (generated)
content/glossary.json          terms and where each is defined (generated)
quiz/questions.json            practice questions (generated)
assets/favicon.svg             the course icon
revamp/                        outline.json, build.py, quiz and glossary sources, the revamp plan
prompts/                       the authoring contract for this course
```

The previous version was its own React app with 24 long lessons. `content/legacy.json` maps every old
lesson URL to its new lessons, and the shell imports progress saved under `kubernetes-learning-progress`.

## Working on the course

```bash
git clone https://github.com/learn-with-will/course-shell.git ../course-shell
cd ../course-shell
npm ci
npm run dev -- ../kubernetes                  # live preview
npm run validate -- ../kubernetes --strict    # the check the deploy runs
```

After editing `revamp/outline.json`, `revamp/quiz/*.json` or `revamp/glossary/*.json`, run
`python revamp/build.py` in this folder to regenerate the generated files.

## Accuracy

Every manifest was sent to a real Kubernetes 1.37 API server (with the Gateway API CRDs installed), so
field names, defaults, validation errors, RBAC answers and admission decisions shown in the lessons are
real. Behaviour that needs running nodes (scheduling, probes, rollouts, autoscaling) is taken from the
official documentation, and its output appears only where the docs show it, introduced as "something like
this". Kustomize and Helm output is from kubectl 1.37 and Helm 4.3.1. See
`prompts/kubernetes-authoring-prompt.md`.
