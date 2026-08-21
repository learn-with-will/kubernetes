# Kubernetes Learning Portal

A **frontend-only** Kubernetes course: read Markdown lessons, take quizzes, and track
your progress — all in the browser. No sign-up, no backend.

## What this is

The portal shell is built with React 19, Vite, TypeScript, React Router, Tailwind CSS v4,
`marked`, and PrismJS. It renders a **24-lesson curriculum** that takes you from "what is
Kubernetes?" through the core objects you use every day — Pods, Deployments, and Services —
and on to configuration, storage, health probes, resource management, Ingress, rolling updates,
StatefulSets, RBAC, autoscaling, Helm, observability, network policies, and Operators, ending in
an end-to-end production capstone. Every lesson is written in plain, welcoming English and
verified against primary sources (see **Sources** below).

Progress, bookmarks, and quiz scores live in `localStorage` under `kubernetes-learning-*` keys, so
nothing leaves your machine.

## Run it locally

```bash
npm install
npm run dev      # start the dev server
npm run build    # type-check + production build into dist/
npm run preview  # serve the production build
```

## How the content works

The app is **data-driven** — adding a lesson needs no code changes:

1. Write the lesson Markdown in `public/content/<level>/<slug>.md` with YAML front-matter
   (including a `summary`).
2. Add a quiz at `public/quizzes/lesson-NN.json`.
3. Regenerate `public/content/course-manifest.json` from the front-matter (the manifest is
   generated, so it can't drift).

> **Code fences** must declare one of the highlighted languages: `yaml` (the primary language —
> every manifest), `bash` (kubectl and shell commands), `json` (API objects and `kubectl -o json`
> output), or `text` (cluster output, tables, diagrams); see `src/core/prism.ts`.

## Curriculum

**Beginner — the foundations:** what is Kubernetes? · containers & images · Kubernetes
architecture · Pods · kubectl & your first cluster · YAML & manifests · Deployments & ReplicaSets ·
Services & networking.

**Intermediate — running real workloads:** labels, selectors & namespaces · ConfigMaps & Secrets ·
volumes & persistent storage · health checks & probes · resource requests, limits & QoS · Ingress &
external access · rolling updates & rollbacks · StatefulSets & DaemonSets.

**Advanced — production & platform:** RBAC & cluster security · autoscaling · Jobs & CronJobs ·
Helm · observability · network policies & Pod security · Custom Resources & Operators · production
capstone.

## Accuracy: no hallucination

Every definition, default, and claim is verified against primary sources. The per-lesson authoring
contract lives in `prompts/kubernetes-authoring-prompt.md`.

**Sources:**

- **Kubernetes documentation** — <https://kubernetes.io/docs/> — the primary source: Concepts,
  Tasks, and the API/`kubectl` reference.
- **Kubernetes Glossary** — <https://kubernetes.io/docs/reference/glossary/> — canonical
  definitions of every term.
- **kubectl reference** — <https://kubernetes.io/docs/reference/kubectl/> — command and flag
  reference.
- **Helm documentation** — <https://helm.sh/docs/> — the package manager used in the advanced tier.
- **CNCF** — <https://www.cncf.io/> — the Cloud Native Computing Foundation, Kubernetes' home.

## Deploying

Pushing to `main` triggers `.github/workflows/deploy.yml`, which builds with
`BASE_PATH=/<repo>/` and publishes `dist/` to GitHub Pages.

---

React 19 · Vite · TypeScript · React Router · Tailwind CSS v4 · marked · PrismJS ·
localStorage.
