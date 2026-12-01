# Kubernetes course: revamp plan

Draft, 2026-12-01. Goal: rebuild the Kubernetes course in the same **guided** format as the Docker
revamp (finished 2026-11-29, waiting to publish) and the courses before it (Angular, Kafka, Design
Patterns, Prompt Engineering, Rust): an ordered path in tracks and chapters, chapters and lessons
named by nouns, lessons that are easy to read, every manifest and command checked against the
official docs, and nothing invented.

**Approved 2026-12-01** with the defaults in §7: (b) API-server lab + docs, 64 lessons, Gateway API
hands-on with Ingress as a concept, kind, Kustomize + Helm + GitOps, Corner Café. Work happens in the
worktree `kubernetes-revamp`, branch `revamp/topics`; the live course and the local `kubernetes/`
checkout are untouched.

## Status (2026-12-01)

- **Step 0 done.** Worktree `kubernetes-revamp` (branch `revamp/topics` from `53fcfb4`). Lab in the
  session scratchpad `k8s/`: `kubectl.exe` 1.37.3 (sha512 matched), envtest 1.37.0 Windows
  kube-apiserver + etcd (sha512 matched; server reports v1.37.0), Helm 4.3.1 (sha256 matched;
  Kustomize v5.8.1 inside kubectl). The API server runs with RBAC, a static admin token and default
  admission; tested: server dry-run rejects `replicas: "3"` with the real error, and a `restricted`
  namespace prints the real Pod Security warning. Private shell worktree `course-shell-k8s` (detached
  `af8112b` = `feature/extensionless-file-tabs`, so `# Dockerfile` tabs work; `node_modules` is a
  junction to `course-shell/node_modules`: unlink it first when removing); launch entry
  `kubernetes-revamp-dev` (4211).
- **Step-0 facts** (kubernetes.io, kind, GitHub, helm.sh, 2026-12-01): ingress-nginx maintenance
  stopped and the project retired in March 2026; native sidecars stable since 1.33 (first in 1.28);
  ValidatingAdmissionPolicy stable 1.30; ephemeral containers stable 1.25; CronJob time zones stable
  1.27; kind v0.33.0 defaults to Kubernetes 1.37.0 (`kindest/node:v1.37.0`); kind v0.24.0 added
  "out-of-the-box support for network policy" (kube-network-policies); **cloud-provider-kind**
  provides LoadBalancer Services, Ingress (since v0.9.0) and Gateway API (Gateway + HTTPRoute,
  conformance-tested, on by default) and kind's Ingress page recommends it, so 13.3 needs no other
  controller (its README still says "very alpha state"); metrics-server installs from
  `releases/latest/download/components.yaml`, `--kubelet-insecure-tls` is "for testing purposes
  only", 0.9.x supports 1.34+; Helm 4: server-side apply by default for new releases, kstatus
  status, plugin redesign (post-renderers are plugins), `--atomic` → `--rollback-on-failure`,
  `--force` → `--force-replace`; Gateway API latest release v1.7.0. Still to read at the lesson:
  Gateway API install asset names, metrics-server latest version, Envoy Gateway not needed.
- **Step 1 done, waiting for your review.** React app removed (`src/`, `public/`, `scripts/`,
  `index.html`, `package*.json`, TS/Vite configs; all in git history); `course.json` guided (3 tracks,
  4 kinds, brand `#326ce5` with the app's scale, favicon in `assets/`); `deploy.yml` calls the shell's
  reusable workflow; `revamp/outline.json` (generated once by scratchpad `make_outline.py`, edit the
  JSON from now on) → `python revamp/build.py` → `content/topics.json`, `content/legacy.json` (24 old
  lessons), `revamp/OUTLINE.md`. Old manifest and the 144 old questions in `revamp/old/`. Five
  lessons keep their old slug: `containers-and-images`, `pods`, `deployments-and-replicasets`,
  `rolling-updates-and-rollbacks`, `production-capstone`. `validate` fails only because no lesson or
  quiz exists yet. Outline approved 2026-12-01.
- **Step 2 (samples) written, waiting for your review:** 2.2 *Nodes* (concept, stepped diagram
  from `kubectl apply` to a running container, heartbeats) and 6.1 *Deployments* (how-to with the
  café API). Facts from the raw kubernetes/website sources (components, architecture, nodes,
  controller, kube-scheduler, deployment, replicaset); kind node names (`cafe-worker2`) from kind
  v0.33.0's own source. Real output from the 1.37 lab: the defaults the API server fills in, the
  selector/labels mismatch error, `spec.selector ... field is immutable`, `kubectl scale` undone by
  the next `apply`, and kubectl 1.37's delete message `pod "…" deleted from cafe namespace`.
  Output blocks that need running Pods (`get deployments`, `get rs`, `get pods --show-labels`) follow
  the docs' examples with the café's names, introduced as "something like this". Prose about 1,150
  and 930 words; no sideways scroll at 375 px (the diagrams scroll inside their box, as in Docker).
  Lab gotcha: without a controller manager no `default` service account exists, so Pods need
  `kubectl create sa default -n <ns>` first.
- **Track 1 written** (2026-12-01, "Continue Track 1", samples accepted unchanged): chapters 1–7,
  **22 lessons, 83 quiz questions, 81 glossary terms**, one commit per chapter (09db6ab..b40746f).
  `validate` passes (51 advisory notes, mostly forward mentions of "Deployment" in early lessons, which
  point ahead on purpose); all 22 pages checked at 375 px (no page scroll, no overflowing text or
  tables). Every doc quote checked against the raw kubernetes/website sources; kind behaviour against
  kind v0.33.0's source (node names, context set/removed, default iptables proxy mode, Pod subnet
  10.244.0.0/16, `kind load` targets all nodes). Real output from the 1.37 lab used in lessons: YAML
  type errors (`1.10`, `yes`, `on`), tab and indent parse errors, unknown-field errors (server dry run
  only), Pod update refusal, generated Pod YAML, `kubectl explain`, `api-resources`, `get nodes`
  columns, label selector results, `kubectl diff` exit codes, Service cluster IP/NodePort allocation,
  `<pending>` LoadBalancer, out-of-range nodePort error (not caught by dry run), `Endpoints: <none>`,
  and `kubectl apply -f k8s/` on a fresh cluster failing for files before `namespace.yaml`. The café
  API ran locally with Node (bad `PORT` → `ERR_SOCKET_BAD_PORT`). Facts found: kind's known issue with
  the containerd image store (workaround `docker image save --platform` + `kind load image-archive`);
  cloud-provider-kind needs an administrator shell on Windows (sudo on macOS/WSL2) and maps LoadBalancer
  IPs to a `localhost` port there; ipvs deprecated since 1.35; Endpoints API deprecated since 1.33;
  kubectl 1.37 delete message names the namespace. `html` added to `codeLanguages`. Waiting at step 4
  (check-in) before Track 2.
- **Track 2 written** (2026-12-01, "Continue Track 2"): chapters 8–13, **42 lessons, 153 quiz questions,
  144 glossary terms** in total, one commit per chapter (22931f5..235670b). `validate` passes; all 20 new
  pages checked at 375 px (one overflowing inline command moved into a code block). Story change: the
  database first runs as a plain Deployment in 8.2 (losing its data, which motivates chapter 11), moves
  to a claim in 11.3 and to a StatefulSet in 11.4. Café API versions: 2.0 (Docker course's `pg` version,
  run with local Node: `ENOTFOUND cafe-db`, `ECONNREFUSED`), 2.1 adds `/ready` (`SELECT 1`; with the
  database down, `/health` 200 and `/ready` 500, checked with Node). Real 1.37 API-server output used:
  immutable ConfigMap error, Secret base64/`describe` output, `successThreshold` must be 1, `400m` memory
  warning, LimitRange defaults/QoS/max refusal, `memory: 400m` warning, kind's `standard` StorageClass
  (from kind's source) and a `Pending` claim, claim spec immutable, ClusterIP→headless `may not change
  once set`, Job `restartPolicy` refusal and defaults, CronJob table, `CRON_TZ` and unknown time zone
  refusals, DaemonSet update defaults, Ingress `pathType` required, and Gateway API v1.7.0 CRDs loaded into
  the lab (from the official release asset) to validate Gateways and HTTPRoutes (`Prefix` vs `PathPrefix`,
  backend port required). Not checkable in the lab: ResourceQuota enforcement (needs the controller
  manager), so quota errors are quoted from the docs' example. cloud-provider-kind (source on main,
  v0.12.0 latest): installs the Gateway API CRDs itself (gateway-api v1.7.0), creates GatewayClass and
  IngressClass `cloud-provider-kind`, supports weights, HTTPS listeners, RequestRedirect and header
  filters, but not URLRewrite, so the Gateway sends everything to the website, which keeps forwarding
  `/api/`. Facts: kind keeps the control-plane taint on multi-node clusters (kind source); Ingress API
  frozen, Ingress NGINX retired (maintenance ended March 2026); Git Bash needs `MSYS_NO_PATHCONV=1` for
  `openssl -subj`. Waiting before Track 3.
- **Track 3 written** (2026-12-01, "Continue Track 3"): chapters 14–21, **all 64 lessons, 240 quiz questions,
  206 glossary terms**, one commit per chapter (12765ee..457b7d6). `validate --strict` passes; every Track 3
  page checked at 375 px (two fixes: long affinity field names moved into a code block, a wide table turned
  into a list). Real 1.37 output used: `kubectl auth whoami`, service account tokens, RBAC `can-i` answers and
  Forbidden message, immutable `roleRef`, Pod Security warnings and refusals (and that enforce doesn't apply to
  Deployments), a compliant securityContext, NetworkPolicy validation, a working ValidatingAdmissionPolicy (deny
  `latest`/untagged), node labels/taints/cordon, PDB table, HPA `<unknown>` targets and `kubectl autoscale
  --cpu`, metrics-server patch, Kustomize v5.8.1 builds (hash names, `commonLabels` deprecation, `-k`
  required), Helm 4.3.1 (`helm create`/`lint`/`template`, metrics-server chart 3.14.0, quoting, selector clash),
  a Backup CRD with schema validation, removed API versions refused. The final build: 21 objects; the API
  passes `restricted`, nginx/PostgreSQL/report Job don't, everything passes `baseline`, so the prod namespace
  enforces `baseline` and warns/audits `restricted` (stated in the lesson as remaining work). Facts: release
  cadence ~3/year, ~14 months support (12 + 2 maintenance), skew rules, no skipping minor versions; Helm 4 changes
  from its docs; VPA modes from the VPA page (the general autoscaling page still says no in-place, noted);
  OpenGitOps principles; kubectl `debug --copy-to` drops labels/probes by default. Next: steps 6–7, then 8.
- **Steps 6–7 done** (2026-12-01, "Yes, do steps 6-7"): ed5e295 = home copy (featured lesson 6.1 with an
  8-line Deployment, a health-check quiz preview, search examples), README, guided authoring contract with a
  "where volatile facts live" table (replacing the React-era prompt). Checked on the dev server: all 24 old
  lesson URLs (5 kept slugs open the lesson; 19 go to `/lessons?from=` with a banner naming the old lesson and
  its replacements), all 24 old `/lesson/<slug>/quiz` URLs open the right chapter's quiz, progress import from
  `kubernetes-learning-progress` ({completedLessons, bookmarkedLessons}, ids `lesson-NN`) marks the mapped
  lessons and is idempotent, the old key is left in place, the theme key `kubernetes-learning-theme` is the
  same as before; home, lessons, quiz, quick quiz, dashboard and saved pages fit 375 px; home checked in dark
  mode. Only step 8 (publish) is left; it needs your OK, and the Docker course plus the shell's
  `feature/extensionless-file-tabs` branch should go first.

---

## 1. Where the course is today

| | Today (live, `origin/main` = `53fcfb4`) | After the revamp |
|---|---|---|
| App | its **own React app** (`src/`, Vite, React Router), not the shared course shell | content-only repo on the shared shell (`course.json` + `content/` + `quiz/`), `format: "guided"` with `tracks` and `kinds` |
| Structure | 3 levels × 8 lessons, no chapters | 3 tracks, 21 chapters |
| Lessons | 24 long lessons of 1,821–2,189 words (47.4k words, 16–24 min each) | 64 lessons of about 900–1,200 words (6–8 min) |
| Lesson frame | the same 14 headings in every lesson (*Learning Objectives, Why It Matters, Concept Explanation, Key Terminology, Options and Trade-offs, Worked Example, Real World Analogy, Examples, Common Mistakes, Best Practices, Summary, Flash Cards, Exercises, Further Reading*) | *Why you need it* → noun sections → *Common mistakes* → *Recap* |
| Kinds | none (beginner / intermediate / advanced only) | Concept, How-to, Project, Fix it |
| Quiz | 144 questions, exactly 6 per lesson | about 210 (at least 8 per chapter), each checked against the new text |
| Glossary | none | `content/glossary.json`, about 100 terms |
| Examples | a different app in almost every lesson: `web`, `shop/api`, `myapp`, `ghcr.io/acme/web-app`, `widgets.example.com`, `example/node-agent`, `backup-tool` | one running example: Corner Café's ordering app, continued from the Docker course (see §3) |
| Diagrams | box-drawing ASCII art in 7 lessons | stepped diagrams and small tables where they help |
| Currency | the authoring prompt told writers to avoid release numbers ("as of writing"), so no lesson says which Kubernetes it describes | facts checked against Kubernetes 1.37 (see §5) |

**Problems found (the same kind Docker and Kafka had):**

- **Not on the shell.** The course runs its own copy of the old React app, so it misses sign-in and
  progress sync, search, tracks, glossary, file tabs and myth/fact quotes.
- **Long, template-shaped lessons.** Every lesson has the same 14 sections, so each one restates its
  ideas several times (objectives, explanation, terminology, summary, flash cards) and runs 16–24
  minutes. Beginners can't see where one idea ends.
- **Terms before they are taught.** Lesson 1's objectives already use *declarative*,
  *reconciliation* and *control plane*; lesson 2 brings in OCI and the Container Runtime Interface
  before the learner has seen a Pod.
- **Order.** Labels and selectors (L9) come after Deployments (L7), which already depend on
  `matchLabels`. Rolling updates (L15) come after Ingress (L14). Jobs are in the advanced tier.
- **Gaps.** No Kustomize, no scheduling (affinity, taints, topology spread), no node maintenance
  (drain, PodDisruptionBudgets), no graceful shutdown, no native sidecar containers, no in-place
  resize, no admission policies, nothing on versions and upgrades.
- **Out of date.** The Ingress lesson recommends ingress-nginx, which the Kubernetes project has
  retired (blog post "Ingress NGINX Retirement: What You Need to Know", 2025-11-11), and calls
  Gateway API "an evolving successor", although its Gateway and HTTPRoute are stable. The Helm
  lesson describes Helm 3; the Helm docs now default to Helm 4 (4.3.1). Images are pinned to
  `nginx:1.27` and `postgres:16`.
- **No running example.** The learner never sees one app grow from a Pod to a Deployment, a
  Service, a database with storage and a secured production setup.

**Repository notes.** The local `kubernetes/` checkout is on `claude/kubernetes-learning-portal-lvkc2g`
(a cloud agent's branch, same commit as `origin/main`, clean), and its `origin/HEAD` points at that
branch, so the GitHub default branch may still be the agent's branch: checked at step 8 before
publishing (the `github-pages` environment branch-policy gotcha). Progress is stored under
`kubernetes-learning-progress` with lesson ids `lesson-01` … `lesson-24`; `legacy.json` carries it
over, as it did for Kafka.

---

## 2. Rules for every lesson (as in the Docker revamp)

- **Chapter and lesson titles are nouns** (*Pods*, *Services*, *Persistent volumes*), never
  commands, questions or "Pitfall: ..." titles.
- **One lesson covers one small topic in full, and each idea is taught once.** Later lessons link
  back instead of re-explaining (selectors are taught in 5.3; 6.1 and 7.1 only use them).
- **Length:** 900–1,200 words (6–8 minutes). If a topic needs more, split it; never pad.
- **Frame:** *Why you need it* (a real problem at the café) → sections named by nouns, each
  starting with `> **Key idea:** ... **one bold word** ...` → *Common mistakes* (1–5) → *Recap*
  (3–6 points) → closing line "**You now know ...** Next, ...". How-to lessons have a `## Try it`;
  projects use the fixed project sections; Fix-it lessons use *What you see / Why it happens / How to
  fix it / Recap*.
- **Plain language:** every term is explained in normal words the first time it appears; no lesson
  uses a term that a later lesson teaches. `> **You might think:** / > **Actually:**` for the classic
  myths: "Kubernetes is a container runtime", "Kubernetes removed Docker, so Docker images don't
  work", "a Pod is a container", "deleting a Pod deletes the app", "Secrets are encrypted",
  "a liveness probe should check the database", "limits are what the scheduler uses",
  "a Service load-balances HTTP requests", "a NetworkPolicy works on every cluster".
- **Every version-dependent claim names the release** ("in-place Pod resize is stable since
  Kubernetes 1.35") and the course says "as of Kubernetes 1.37".
- **Visuals only where they help:** stepped diagrams (`@steps`, at most 3 actors) for what happens
  between `kubectl apply` and a running container, a rolling update, a request through a Service, Pod
  termination, admission, an operator's reconcile loop; small tables (at most 3 short columns) instead
  of ASCII boxes. No screenshots.
- **Code blocks** start with the file path (`# k8s/api-deployment.yaml`) so the shell shows a file
  tab; at most 25 lines per block. Terminal output goes in a `text` block, only where it was produced
  or where the docs show it (see §5).

---

## 3. The running example: Corner Café's ordering app

The same café as the Docker, Angular, Clean Architecture and Kafka courses. At the end of the Docker
course the café runs `web` (nginx), `api` (Node.js) and `db` (PostgreSQL) with Compose on one
server. Now the café grows: a second shop, a lunch rush that one server can't take, and deploys that
must not take the site down. That is the problem Kubernetes solves.

- **Images:** `cafe-api` and `cafe-web`, built in the Docker course. Lesson 3.3 gives the few files
  (`server.js`, `package.json`, `Dockerfile`, the nginx config) for learners who start here, and
  loads the images into the local cluster with `kind load docker-image`. Exact tags are taken from
  the Docker course at step 1. Track 1 uses the API version without a database (menu kept in
  memory); Track 2 switches to the PostgreSQL version.
- **Cluster:** a local kind cluster named `cafe` with one control-plane node and two workers, so
  scheduling, DaemonSets, spreading and draining can be shown.
- **Namespace** `cafe`; later a second team (the kitchen) gets read-only access.
- **Pressure points:** the server that dies during lunch (1.1, 6.1), a typo in an image tag (4.3), the
  web page that can't reach the API (7.4), the database password (8.2), a deploy that drops orders
  (9.3), a memory leak at lunchtime (10.4), orders lost when the database Pod moves (11.3, 11.4), the
  nightly sales report (12.2), customers reaching the site by name over HTTPS (13.3), the kitchen team
  who should only read (14.2), the web Pod that can talk straight to the database (14.4), the node
  that needs a security patch (15.3), the lunch rush (16.1), staging and production settings (17.1).

Track 1 runs the café's API and website on a local cluster. Track 2 adds configuration, health
checks, resources, the database with storage, scheduled jobs and real traffic routing. Track 3
secures, scales, packages and operates it.

---

## 4. Outline: 3 tracks, 21 chapters, 64 lessons

"From" = the old lessons whose content moves into the new lesson (every old lesson is used at least
once; see §4.1). Where a new lesson is mostly one old lesson, it may keep that lesson's slug so the
old URL opens it directly (decided at step 1; candidates: `containers-and-images`, `pods`,
`deployments-and-replicasets`, `rolling-updates-and-rollbacks`, `production-capstone`).

### Track 1: Foundations (beginner)
*From "why Kubernetes" to the café's API and website running on your own cluster.*

#### 1. Kubernetes
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 1.1 | **Container orchestration** | Concept | The café after the Docker course: one server, and what goes wrong (the server dies at lunch, a crashed container nobody restarts, more customers than one machine can serve, updates by hand); orchestration; desired state and reconciliation in plain words (stepped diagram: want 3, have 2, start 1). | L1 |
| 1.2 | **Kubernetes** | Concept | The official definition word by word; "K8s"; from Google's Borg to the CNCF; what Kubernetes does and what it leaves to you (no builds, not a full platform); a cluster = control plane + nodes in one paragraph; where clusters come from (local, managed, self-built). | L1 |
| 1.3 | **Container images and runtimes** | Concept | A refresher for learners who skip the Docker course: image, container, registry, tag; Kubernetes runs OCI images through a container runtime (containerd, CRI-O) via the CRI; "Kubernetes removed dockershim in 1.24" does not mean Docker-built images stop working. | L2 |

#### 2. Cluster architecture
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 2.1 | **The control plane** | Concept | The API server (the only door), etcd (the cluster's memory), the scheduler, the controller manager, the cloud controller manager; everything talks through the API server. | L3 |
| 2.2 | **Nodes** | Concept | kubelet, container runtime, kube-proxy; add-ons (cluster DNS, the network plugin) in one line each; what happens between `kubectl apply` and a running container (stepped diagram). | L3 |

#### 3. Your first cluster
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 3.1 | **Local clusters** | How-to | kind, minikube, Docker Desktop and k3d compared; install kubectl (within one minor version of the cluster) and kind; `kind create cluster` with a config file: one control-plane node and two workers; `kubectl get nodes`; deleting a cluster. | L5 |
| 3.2 | **kubectl** | How-to | The command's shape (verb, type, name, flags); `get`, `describe`, `explain`, `api-resources`; output formats (`-o wide`, `-o yaml`, JSONPath); finding the control-plane parts from 2.1 in `kube-system`. | L5 |
| 3.3 | **The café's images** | How-to | The API and website files (short, from the Docker course), `docker build`, `kind load docker-image`; why a cluster has its own image store; why not to use `:latest` (pull policy). | *(new)* |

#### 4. Pods
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 4.1 | **Pods** | How-to | One or more containers sharing a network address and storage; the café API's first Pod manifest; `kubectl apply`, `get pods -o wide`, `logs`, `port-forward`, `delete`. | L4 |
| 4.2 | **The Pod lifecycle** | Concept | Phases (Pending, Running, Succeeded, Failed, Unknown), container states, `restartPolicy`, restart back-off; a deleted Pod is gone for good (which is why 6.1 exists). | L4 |
| 4.3 | **A Pod that won't start** | Fix it | `ImagePullBackOff` (typo, image not loaded into kind, `:latest`), `CrashLoopBackOff` (`logs --previous`), `Pending` (the events in `describe`). | L4 |

#### 5. Objects and manifests
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 5.1 | **YAML for Kubernetes** | Concept | Maps, lists, indentation, `---` between documents; quoting traps (`"1.10"`, `yes`); multi-line strings; what kubectl prints for broken YAML. | L6 |
| 5.2 | **Manifests** | How-to | `apiVersion`, `kind`, `metadata`, `spec`, `status` (desired vs. observed); API groups and versions; a starter file from `kubectl create ... --dry-run=client -o yaml`; `kubectl explain`; `apply` vs. `create`; `kubectl diff`; a `k8s/` folder in Git. | L6 |
| 5.3 | **Labels and selectors** | Concept | Labels on the café's Pods (`app`, `tier`); equality and set selectors, `-l`; the recommended `app.kubernetes.io/*` labels; annotations for everything else. | L9 |
| 5.4 | **Namespaces** | How-to | The namespaces a new cluster has; a `cafe` namespace; `-n` and a default namespace for the context; namespaced vs. cluster-wide objects; deleting a namespace deletes everything in it. | L9 |

#### 6. Deployments
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 6.1 | **Deployments** | How-to | Deployment → ReplicaSet → Pods (stepped diagram); the café API with 3 replicas; delete a Pod and watch it come back; `kubectl scale`; owner references. | L7 |
| 6.2 | **Rolling updates and rollbacks** | How-to | Change the image; `RollingUpdate` vs. `Recreate`; `maxSurge` / `maxUnavailable` (stepped diagram); `rollout status`, `history`, `undo`; a bad tag stuck mid-rollout; why health checks (9.1) make updates safe. | L15 |

#### 7. Services
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 7.1 | **Services** | How-to | Pod addresses change; a ClusterIP Service for the API: selector, `port`, `targetPort`; EndpointSlices; calling it from a throwaway Pod (`kubectl run --rm -it`) and with `port-forward`. | L8 |
| 7.2 | **Service discovery** | Concept | Cluster DNS: `cafe-api`, `cafe-api.cafe`, the full `.svc.cluster.local` name; how a Service's virtual address reaches a Pod (kube-proxy, stepped diagram); connection-level, not request-level, balancing. | L8 |
| 7.3 | **Service types** | Concept | ClusterIP, NodePort, LoadBalancer, ExternalName; headless in one line (more in 11.4); LoadBalancer on kind (cloud-provider-kind, checked at step 0); why web traffic usually enters through a Gateway (ch. 13). | L8, L14 |
| 7.4 | **A Service with no endpoints** | Fix it | The website can't reach the API: selector vs. labels, wrong `targetPort`, Pods not ready, wrong namespace; `get endpointslices`, `describe service`, a debug Pod. | L8 |
| 7.5 | **Project: the café on your cluster** | Project | Namespace `cafe`; Deployments and Services for `api` and `web` (nginx forwarding `/api/`); one `kubectl apply -f k8s/`; scale, update, roll back; open the site through `port-forward`. | *(new)* |

### Track 2: Running real apps (intermediate)
*Configuration, health checks, resources, the database with storage, more workload types, and
traffic from outside.*

#### 8. Configuration
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 8.1 | **ConfigMaps** | How-to | Settings outside the image (opening hours, `LOG_LEVEL`); as environment variables and as files; what happens when one changes (env needs a restart, mounted files update later, `subPath` never); immutable ConfigMaps. | L10 |
| 8.2 | **Secrets** | How-to | The database password; `kubectl create secret generic`; base64 is not encryption; who can read Secrets; encryption at rest; files vs. env; keeping Secrets out of Git (external secret stores in brief). | L10 |

#### 9. Health checks
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 9.1 | **Probes** | Concept | Liveness, readiness, startup: what each failure does (restart vs. no traffic); `httpGet`, `tcpSocket`, `exec`, `grpc`; the timing fields. | L12 |
| 9.2 | **Probe design** | How-to | Probes for the café: readiness may check the database, liveness must not (a database outage would restart every API Pod); a startup probe for slow starts; reading probe failures in `describe`. | L12 |
| 9.3 | **Pod termination** | Concept | What happens on delete or rollout (stepped diagram: removed from the Service and `SIGTERM` at the same time → grace period → `SIGKILL`); `terminationGracePeriodSeconds`, `preStop`; why a deploy can drop orders and how to stop it. | *(new)* |

#### 10. Resources
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 10.1 | **Requests and limits** | Concept | CPU (millicores) and memory units; requests = what the scheduler reserves, limits = the ceiling; CPU is throttled, memory is OOM-killed; sizing the café API; in-place resize (stable since 1.35) in brief. | L13 |
| 10.2 | **QoS classes and eviction** | Concept | Guaranteed, Burstable, BestEffort; which Pods go first when a node runs short; node-pressure eviction vs. an OOM kill. | L13 |
| 10.3 | **Quotas and defaults** | How-to | A LimitRange with defaults for `cafe`, a ResourceQuota with caps; what someone over the quota sees. | L13 |
| 10.4 | **A container that keeps restarting** | Fix it | Restarts at lunchtime: `OOMKilled` and exit code 137, a liveness probe that fails under load, `CrashLoopBackOff`; `describe` (Last State), `logs --previous`, events. | *(new)* |

#### 11. Storage
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 11.1 | **Volumes** | Concept | A container's files vanish on restart; Pod volumes: `emptyDir`, `configMap` / `secret` (ch. 8), `hostPath` and why to avoid it; `volumeMounts`. | L11 |
| 11.2 | **Init and sidecar containers** | Concept | Init containers run first (wait for the database); sidecar containers (`restartPolicy: Always` in `initContainers`) start before and stop after the app; a log sidecar sharing an `emptyDir`. | L4 |
| 11.3 | **Persistent volumes** | How-to | PersistentVolume, PersistentVolumeClaim, StorageClass; dynamic provisioning (kind's `standard` class); access modes, reclaim policy; PostgreSQL with a claim; what survives deleting the Pod, the claim, the namespace. | L11 |
| 11.4 | **StatefulSets** | How-to | The café's PostgreSQL as a StatefulSet: stable names (`db-0`), a headless Service, `volumeClaimTemplates`, ordered start; why running databases yourself is hard (operators in 19.2, managed databases). | L16 |

#### 12. Workloads
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 12.1 | **Jobs** | How-to | The database migration as a Job; `completions`, `parallelism`, `backoffLimit`, `activeDeadlineSeconds`, `ttlSecondsAfterFinished`; `kubectl wait`. | L19 |
| 12.2 | **CronJobs** | How-to | The nightly sales report; schedule syntax, `timeZone`, `concurrencyPolicy`, history limits, missed runs; running one now with `kubectl create job --from=cronjob/...`. | L19 |
| 12.3 | **DaemonSets** | How-to | One Pod per node (a log collector); why it skips the control-plane node unless it tolerates its taint (details in 15.1); update strategy. | L16 |

#### 13. Traffic from outside
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 13.1 | **Ingress** | Concept | Ingress rules plus an Ingress controller; host and path routing; TLS; `ingressClassName`; ingress-nginx is retired; the Ingress API still works but new features go to Gateway API. | L14 |
| 13.2 | **Gateway API** | Concept | GatewayClass, Gateway, HTTPRoute and who owns each (platform team vs. app team); what it fixes compared with Ingress; implementations. | L14 |
| 13.3 | **HTTP routing** | How-to | A Gateway API implementation on kind (chosen at step 0 from its docs); a Gateway and HTTPRoutes for the café (`/` → web, `/api` → API); host names; TLS from a Secret; a canary with weighted `backendRefs`. | L14 |
| 13.4 | **Project: the whole café on Kubernetes** | Project | Web, API and PostgreSQL (StatefulSet, claim, Secret), a ConfigMap, probes, requests and limits, a migration Job, the nightly report, a Gateway route; a rolling update with no failed orders. | *(new)* |

### Track 3: Kubernetes in production (advanced)
*Deep dives, picked as you need them. Chapters 14–20 can be taken in any order; chapter 21 comes
last.*

#### 14. Security
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 14.1 | **Authentication and kubeconfig** | Concept | The kubeconfig file (clusters, users, contexts) and switching contexts safely; how the API server identifies you (certificates, tokens, OIDC); service accounts and their tokens; turning off token mounting. | L5, L17 |
| 14.2 | **RBAC** | How-to | Role, ClusterRole, RoleBinding, ClusterRoleBinding; verbs and resources; read-only access for the kitchen team, a service account for the report job; `kubectl auth can-i`; least privilege. | L17 |
| 14.3 | **Pod security** | How-to | `securityContext` for the café API (non-root, read-only root file system, no privilege escalation, drop all capabilities, `RuntimeDefault` seccomp); Pod Security Standards and the `restricted` namespace label; PodSecurityPolicy was removed in 1.25. | L22 |
| 14.4 | **Network policies** | How-to | By default every Pod can reach every Pod; a default-deny policy, then web → API → database; allowing DNS; only enforced if the network plugin supports it (kind's default plugin: checked at step 0). | L22 |
| 14.5 | **Admission control** | Concept | What happens to a request after authorization (stepped diagram); built-in admission (LimitRange, Pod Security); ValidatingAdmissionPolicy with CEL ("images must come from our registry"); webhooks and policy engines in brief. | *(new)* |

#### 15. Scheduling
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 15.1 | **Node selection** | Concept | How the scheduler picks a node (filter, then score); `nodeSelector`, node affinity; taints and tolerations (the control-plane taint); keeping the database on the node with the fast disk. | *(new)* |
| 15.2 | **Spreading Pods** | How-to | Pod anti-affinity and topology spread constraints so one node failing doesn't take every API Pod; zones in managed clusters; priority classes in brief. | *(new)* |
| 15.3 | **Node maintenance** | How-to | `cordon`, `drain`, `uncordon` on the kind cluster; PodDisruptionBudgets keep enough API Pods running; what a drain does to a bare Pod. | *(new)* |

#### 16. Autoscaling
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 16.1 | **Horizontal Pod Autoscaler** | How-to | metrics-server on kind; an `autoscaling/v2` HPA for the API; a lunch-rush load from a busy-loop Pod; `kubectl get hpa --watch`; scale-down stabilization; why requests must be set. | L18 |
| 16.2 | **Vertical and cluster autoscaling** | Concept | VerticalPodAutoscaler (an add-on) and in-place resize; Cluster Autoscaler and Karpenter add and remove nodes; how the three work together. | L18 |

#### 17. Packaging and delivery
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 17.1 | **Kustomize** | How-to | A base and overlays for `dev` and `prod` (replicas, image tags, a patch); `configMapGenerator` and its hashed names; `kubectl apply -k`, `kubectl kustomize`. | *(new)* |
| 17.2 | **Helm** | How-to | Charts, releases, values; installing a published chart (from an OCI registry); `upgrade`, `rollback`, `uninstall`; Helm 4 and what changed from Helm 3. | L20 |
| 17.3 | **Helm charts** | How-to | A chart for the café: `Chart.yaml`, templates, `values.yaml`; `helm template`, `helm lint`; when Kustomize is enough. | L20 |
| 17.4 | **GitOps** | Concept | Git as the source of truth; pull-based tools (Argo CD, Flux) keep the cluster equal to a repository; from image build to manifest change to sync; drift. Links to the CI/CD Pipelines course. | *(new)* |

#### 18. Observability
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 18.1 | **Logs and events** | How-to | `kubectl logs` (`-f`, `--previous`, `-c`, `-l`, `--since`), `kubectl events`; where logs live on a node and their rotation; cluster-wide logging with a DaemonSet collector (12.3). | L21 |
| 18.2 | **Metrics** | Concept | The resource metrics pipeline (metrics-server, `kubectl top`); full monitoring with Prometheus scraping the API's `/metrics`; the control plane's own metrics; traces in one paragraph. | L21 |
| 18.3 | **Debugging** | How-to | From symptom to cause: `describe`, events, logs, `exec`, `kubectl debug` with an ephemeral container, debugging a node; a checklist. | L21 |

#### 19. Extending Kubernetes
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 19.1 | **Custom resources** | Concept | CustomResourceDefinitions (a `Backup` resource for the café's database); schema validation; `kubectl get` works for them; a CRD alone does nothing. | L23 |
| 19.2 | **Operators** | Concept | A custom controller that runs an app the way a human operator would; the reconcile loop (stepped diagram); a PostgreSQL operator for the café in brief; how to judge one. | L23 |

#### 20. Cluster operations
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 20.1 | **Managed Kubernetes** | Concept | What EKS, GKE and AKS run for you and what stays yours; node pools; shared responsibility; what drives the bill. | *(new)* |
| 20.2 | **Versions and upgrades** | Concept | Three releases a year and about 14 months of patches; the version skew policy; deprecated and removed APIs and how to find them in your manifests; upgrade order (control plane, then nodes with drains from 15.3). | *(new)* |

#### 21. Final project
| # | Lesson | Kind | Content | From |
|---|---|---|---|---|
| 21.1 | **Project: the café in production** | Project | The `cafe` namespace with Pod Security `restricted`, RBAC, network policies, Kustomize overlays, an HPA and a PodDisruptionBudget, a Gateway with TLS, probes and resources, logs and metrics; a release drill: update, watch, roll back. | L24 |

**Totals:**

| Track | Chapters | Lessons |
|---|---|---|
| 1. Foundations | 1–7 | 22 |
| 2. Running real apps | 8–13 | 20 |
| 3. Kubernetes in production | 14–21 | 22 |
| **Total** | **21** | **64** (about 8–9 hours with the hands-on parts) |

Kinds: 28 Concept, 30 How-to, 3 Project, 3 Fix it. Thirteen lessons have no old lesson behind them
(3.3, 7.5, 9.3, 10.4, 13.4, 14.5, 15.1–15.3, 17.1, 17.4, 20.1, 20.2), and 13.3 is mostly new.

### 4.1 Old lessons and where they go (`content/legacy.json`)

The first lesson listed is where the old URL lands when the slug isn't kept; old `/quiz` URLs go to
the chapter of that lesson.

| Old | Slug | → New |
|---|---|---|
| L1 | `what-is-kubernetes` | 1.1, 1.2 |
| L2 | `containers-and-images` | 1.3 |
| L3 | `kubernetes-architecture` | 2.1, 2.2 |
| L4 | `pods` | 4.1, 4.2, 4.3, 11.2 |
| L5 | `kubectl-and-clusters` | 3.1, 3.2, 14.1 |
| L6 | `yaml-and-manifests` | 5.1, 5.2 |
| L7 | `deployments-and-replicasets` | 6.1 |
| L8 | `services-and-networking` | 7.1, 7.2, 7.3, 7.4 |
| L9 | `labels-selectors-namespaces` | 5.3, 5.4 |
| L10 | `configmaps-and-secrets` | 8.1, 8.2 |
| L11 | `volumes-and-persistent-storage` | 11.1, 11.3 |
| L12 | `health-checks-and-probes` | 9.1, 9.2 |
| L13 | `resource-management` | 10.1, 10.2, 10.3 |
| L14 | `ingress-and-external-access` | 13.1, 13.2, 13.3 |
| L15 | `rolling-updates-and-rollbacks` | 6.2 |
| L16 | `statefulsets-and-daemonsets` | 11.4, 12.3 |
| L17 | `rbac-and-security` | 14.2, 14.1 |
| L18 | `autoscaling` | 16.1, 16.2 |
| L19 | `jobs-and-cronjobs` | 12.1, 12.2 |
| L20 | `helm-and-packaging` | 17.2, 17.3 |
| L21 | `observability` | 18.1, 18.2, 18.3 |
| L22 | `network-policies-and-pod-security` | 14.4, 14.3 |
| L23 | `custom-resources-and-operators` | 19.1, 19.2 |
| L24 | `production-capstone` | 21.1 |

Lessons completed or bookmarked in the old app (`kubernetes-learning-progress`,
`{completedLessons, bookmarkedLessons}` with ids `lesson-NN`) are imported once through
`legacy.json`, as the Kafka course does.

---

## 5. How facts and code are checked (the "no-hallucination" contract)

**Sources:** primary ones only: kubernetes.io (concepts, tasks, reference, the API reference, the
blog's release posts), the Kubernetes OpenAPI spec for 1.37, kind.sigs.k8s.io,
gateway-api.sigs.k8s.io and the chosen implementation's docs, helm.sh, kubectl.docs.kubernetes.io
(Kustomize), the metrics-server and Cluster Autoscaler READMEs, Argo CD / Flux docs (brief mentions
only), the official images' Docker Hub pages for image tags. A claim that cannot be checked is left
out.

**Checked today (2026-12-01):**

| Fact | Where |
|---|---|
| Supported releases are 1.37, 1.36, 1.35; latest patches 1.37.3, 1.36.7, 1.35.11 (all 2026-11-25); end of life 2027-10-28, 2027-06-28, 2027-02-28. `dl.k8s.io/release/stable.txt` = `v1.37.3` | kubernetes.io/releases |
| 1.38 is close ("Kubernetes v1.38 Sneak Peek", 2026-11-23): re-checked before publishing | Kubernetes blog |
| Ingress NGINX retired ("Ingress NGINX Retirement: What You Need to Know", 2025-11-11; Steering and Security Response Committee statement 2026-01-29) | Kubernetes blog |
| Gateway, GatewayClass and HTTPRoute "have been part of the Standard Channel of Gateway API since v0.5.0 and are considered stable APIs"; Gateway API v1.6 moved TCPRoute and UDPRoute to Standard (2026-08-03) | gateway-api.sigs.k8s.io, Kubernetes blog |
| In-place Pod resize is stable in 1.35 (blog 2025-12-19) | Kubernetes blog |
| The kube-proxy IPVS backend is scheduled for removal (blog 2026-11-16) | Kubernetes blog |
| Helm 4 is current: docs default to 4.3.1 ("Helm 4 is out!"), 3.22.1 still listed | helm.sh/docs |
| kind's quick start installs v0.33.0 | kind.sigs.k8s.io |
| Real Kubernetes API-server builds for Windows exist: `envtest-v1.37.0-windows-amd64.tar.gz` (kube-apiserver, etcd, kubectl; 56 MB, `.sha512` published) from the Kubernetes SIG project kubernetes-sigs/controller-tools; official `kubectl.exe` v1.37.3 is 63 MB on dl.k8s.io | GitHub releases, dl.k8s.io |

**To check at step 0:** the exact ingress-nginx end date; the release that made native sidecars,
ValidatingAdmissionPolicy, ephemeral containers, CronJob `timeZone` and `kubectl events` stable;
whether kind's default network plugin enforces NetworkPolicies; cloud-provider-kind (LoadBalancer
Services and Gateway API support) and which Gateway API implementation documents a kind setup;
metrics-server on kind (the `--kubelet-insecure-tls` flag); the Kustomize version inside kubectl
1.37; Helm 4's changes that a learner meets; kind's default node image version; the current
`nginx`, `postgres` and `node` image tags (taken from the Docker course where possible).

**What this machine has:** no Docker, no kubectl, no WSL distribution, Hyper-V off; Node 24 and
Python 3.11. So a full local cluster isn't possible without an install by you (decision 1).

**How lessons are checked** (assuming decision 1 = (b), the recommendation):

- **Every manifest goes through a real Kubernetes 1.37 API server** (envtest's kube-apiserver + etcd,
  run natively on Windows in the scratchpad): `kubectl apply --server-side` / `--dry-run=server`
  catches wrong fields, types and enum values exactly as a real cluster would, and fills in defaults
  the lesson can show (`kubectl get -o yaml`). The same server checks what the API server itself
  decides: RBAC (`kubectl auth can-i`), admission (Pod Security labels, LimitRange defaults,
  ResourceQuota, ValidatingAdmissionPolicy), CRDs and their schemas, `kubectl explain`. Gateway API
  CRDs are installed into it so HTTPRoutes are checked too.
- **kubectl client output is real** where it needs no cluster: `kubectl create ... --dry-run=client
  -o yaml`, `kubectl kustomize`, YAML errors; `helm template` and `helm lint` for the Helm lessons.
- **What needs nodes** (Pods actually running, probes, rollouts, DNS, Service routing, HPA scaling,
  network policies, drains) comes from the docs: a behaviour claim needs a sentence on kubernetes.io
  that says so. Output blocks only where the docs show that output, in the docs' shape with the
  café's names, introduced as "something like this" with the values that differ named (Pod name
  suffixes, ages, IPs). No invented timings.
- **The café's own code** (the Node.js API, nginx config) is run with local Node where it needs no
  cluster, as in the Docker course.
- **Quiz:** the 144 old questions are a starting pool only; each kept question is checked against
  the new lesson text.
- Each lesson passes `npm run validate -- ../kubernetes-revamp --strict` (from `course-shell`) and
  every page is checked at 375 px width, from a private detached course-shell worktree
  (`course-shell-k8s`), launch entry `kubernetes-revamp-dev` on port **4211** (free today).

---

## 6. Steps (⏸ = stop for your review)

| Step | What | Result |
|---|---|---|
| 0 | Worktree `kubernetes-revamp`, branch `revamp/topics` from `origin/main` (`53fcfb4`); move this plan into it. Verification setup per decision 1 (downloads checked against their published checksums); the step-0 facts in §5; private course-shell worktree + launch entry. | Clean working copy, lab running |
| 1 ⏸ | Content-only conversion: remove the React app (`src/`, `index.html`, `package*.json`, Vite/TS configs, `public/`, `scripts/`); `course.json` with `format: "guided"`, tracks, kinds, the live brand `#326ce5` (scale taken from the app's `index.css`), `codeLanguages` yaml/bash/powershell/json/docker/javascript/nginx; `deploy.yml` calling the shell's reusable workflow; `revamp/outline.json` + `revamp/build.py` → `content/topics.json`, `content/legacy.json`, `revamp/OUTLINE.md` (plus quiz and glossary from `revamp/quiz/`, `revamp/glossary/`); the 144 old questions kept in `revamp/old/`. | You approve the outline |
| 2 ⏸ | Write **2 sample lessons**: 2.2 *Nodes* (a concept with the stepped "from `kubectl apply` to a running container" diagram) and 6.1 *Deployments* (a how-to with the café API, its manifest checked on the API server). | You approve tone, length, visuals, code |
| 3 | Write Track 1 (chapters 1–7) with quiz and glossary per chapter; commit per chapter. | 22 lessons |
| 4 ⏸ | Short check-in after Track 1. | Feedback applied |
| 5 | Write Track 2 (chapters 8–13), then Track 3 (chapters 14–21); commit per chapter. | 42 more lessons |
| 6 | Quiz pass, glossary, home copy in `course.json` (badge "Kubernetes 1.37", headline, featured lesson and code, quiz preview), README, and a guided authoring prompt in `prompts/` with a "where volatile facts live" table (replacing `kubernetes-authoring-prompt.md`). | `validate --strict` passes |
| 7 ⏸ | Full check: every page at 375 px; all 24 old lesson URLs and their `/quiz` URLs redirect; old progress from `kubernetes-learning-progress` carried over. | Ready to publish |
| 8 ⏸ | Publish: check the repo's default branch and the `github-pages` environment's branch policy; push to `origin/main`; check the live site; portal card (64 lessons, hours, description; edited through a temporary worktree of the portal repo, because the root `index.html` is deleted in the local working copy); switch the local `kubernetes/` checkout to `main`; remove the launch entry, the private shell worktree and the lab. | Live |

**Dependencies on other work:**

- **Docker course first.** This course links to Docker course lessons (images, Compose, the café's
  files). The Docker revamp is finished but not published; it should go live first (its step 8).
- **Shell branch.** Lesson 3.3 shows a `# Dockerfile` block, whose file tab needs course-shell branch
  `feature/extensionless-file-tabs` (`af8112b`, made for the Docker revamp, not pushed yet). The same
  merge to shell `main` serves both courses. Nothing else in the shell needs to change: guided format,
  tracks, glossary, legacy redirects and progress import, stepped diagrams, file tabs and myth/fact
  quotes are on shell `main`.

---

## 7. Decisions for you

1. **How lessons are checked** (the big one).
   (a) **You install Docker Desktop** (Windows, WSL 2): I add kind 0.33, kubectl 1.37.3 and Helm 4,
   and every lesson runs on a real 3-node cluster exactly as a learner would do it, with real output.
   Best fidelity; needs your install (admin rights, maybe a reboot).
   (b) **Recommended: API-server lab + docs**, nothing for you to install. I download into the
   scratchpad, each checked against its published checksum: `kubectl.exe` v1.37.3 (dl.k8s.io, 63 MB),
   `envtest-v1.37.0-windows-amd64.tar.gz` (kube-apiserver + etcd, kubernetes-sigs/controller-tools,
   56 MB) and the Helm 4.3.1 Windows zip (get.helm.sh). Manifests, RBAC, admission and CRDs are
   checked on a real API server; running behaviour comes from the docs (§5). Can switch to (a) later
   and replace "something like this" output with real output.
   (c) Docs only, with manifests checked against the Kubernetes JSON schema (what the Docker course
   did).
2. **Outline size:** 21 chapters / 64 lessons as above (recommended), or 56 by folding 7.2
   into 7.1, 9.2 into 9.1, 10.2 into 10.1, 14.5 into 14.3, 15.1 with 15.2, 16.2 into 16.1, 17.2 with
   17.3 and 20.1 with 20.2.
3. **Traffic from outside:** Gateway API as the hands-on path with Ingress taught as a concept
   (recommended, since ingress-nginx is retired), or hands-on lessons for both.
4. **Local cluster the course teaches:** kind (recommended: the Docker course already uses it, it
   gives multi-node clusters, and it runs on Docker Desktop or Docker Engine), minikube, or Docker
   Desktop's built-in Kubernetes. The others are still named in 3.1.
5. **Delivery depth:** Kustomize + two Helm lessons + a GitOps concept lesson (recommended, links to
   the CI/CD course), or leave GitOps out.
6. **Running example:** Corner Café continued from the Docker course (recommended), or something
   else?
