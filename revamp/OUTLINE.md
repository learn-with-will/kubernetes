# Kubernetes course outline

Generated from `revamp/outline.json` by `revamp/build.py`. Status: ⬜ to write, ✅ written and checked.

## Track: Foundations (beginner)

_From "why Kubernetes" to the café's API and website running on your own cluster._

### 1. Kubernetes

_Why one server stops being enough for the café, and what Kubernetes does about it._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 1.1 | **Container orchestration** | `container-orchestration` | Concept | The café after the Docker course: one server and what goes wrong; orchestration; desired state and reconciliation in plain words (stepped diagram: want 3, have 2, start 1). | L1 `what-is-kubernetes` | ✅ |
| 1.2 | **Kubernetes** | `kubernetes` | Concept | The official definition word by word; K8s; from Borg to the CNCF; what Kubernetes does and leaves to you; a cluster = control plane + nodes; where clusters come from. | L1 `what-is-kubernetes` | ✅ |
| 1.3 | **Container images and runtimes** | `containers-and-images` | Concept | Image, container, registry, tag; Kubernetes runs OCI images through a container runtime (containerd, CRI-O) via the CRI; dockershim removal (1.24) doesn't break Docker-built images. | L2 `containers-and-images` | ✅ |

### 2. Cluster architecture

_The parts of a cluster and what happens between kubectl apply and a running container._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 2.1 | **The control plane** | `control-plane` | Concept | API server (the only door), etcd, scheduler, controller manager, cloud controller manager; everything talks through the API server. | L3 `kubernetes-architecture` | ✅ |
| 2.2 | **Nodes** | `nodes` | Concept | kubelet, container runtime, kube-proxy; add-ons (DNS, network plugin); from kubectl apply to a running container (stepped diagram). | L3 `kubernetes-architecture` | ✅ |

### 3. Your first cluster

_A local three-node cluster, the kubectl tool, and the café's images inside the cluster._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 3.1 | **Local clusters** | `local-clusters` | How-to | kind, minikube, Docker Desktop, k3d compared; install kubectl (version skew) and kind; a cluster config with one control-plane node and two workers; kubectl get nodes; deleting a cluster. | L5 `kubectl-and-clusters` | ✅ |
| 3.2 | **kubectl** | `kubectl` | How-to | Command shape; get, describe, explain, api-resources; -o wide, -o yaml, JSONPath; the control-plane parts in kube-system. | L5 `kubectl-and-clusters` | ✅ |
| 3.3 | **The café's images** | `cafe-images` | How-to | The API and website files from the Docker course; docker build; kind load docker-image; the cluster's own image store; why not :latest (pull policy). | *(new)* | ✅ |

### 4. Pods

_The smallest thing Kubernetes runs: what a Pod is, how it lives and dies, and why one won't start._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 4.1 | **Pods** | `pods` | How-to | Containers sharing a network address and storage; the café API's first Pod manifest; apply, get pods -o wide, logs, port-forward, delete. | L4 `pods` | ✅ |
| 4.2 | **The Pod lifecycle** | `pod-lifecycle` | Concept | Phases, container states, restartPolicy, restart back-off; a deleted Pod is gone for good. | L4 `pods` | ✅ |
| 4.3 | **A Pod that won't start** | `pod-wont-start` | Fix it | ImagePullBackOff (typo, image not loaded, :latest), CrashLoopBackOff (logs --previous), Pending (events in describe). | L4 `pods` | ✅ |

### 5. Objects and manifests

_Describing what you want in YAML files, and naming and grouping what you create._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 5.1 | **YAML for Kubernetes** | `yaml-for-kubernetes` | Concept | Maps, lists, indentation, --- between documents; quoting traps; multi-line strings; what kubectl prints for broken YAML. | L6 `yaml-and-manifests` | ✅ |
| 5.2 | **Manifests** | `manifests` | How-to | apiVersion, kind, metadata, spec, status; API groups and versions; kubectl create --dry-run=client -o yaml; explain; apply vs create; kubectl diff; a k8s/ folder in Git. | L6 `yaml-and-manifests` | ✅ |
| 5.3 | **Labels and selectors** | `labels-and-selectors` | Concept | Labels on the café's Pods; equality and set selectors, -l; recommended app.kubernetes.io labels; annotations. | L9 `labels-selectors-namespaces` | ✅ |
| 5.4 | **Namespaces** | `namespaces` | How-to | A new cluster's namespaces; a cafe namespace; -n and a default namespace for the context; namespaced vs cluster-wide objects; deleting a namespace. | L9 `labels-selectors-namespaces` | ✅ |

### 6. Deployments

_Keeping copies of the API running, and changing versions without stopping it._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 6.1 | **Deployments** | `deployments-and-replicasets` | How-to | Deployment → ReplicaSet → Pods (stepped diagram); the café API with 3 replicas; self-healing; kubectl scale; owner references. | L7 `deployments-and-replicasets` | ✅ |
| 6.2 | **Rolling updates and rollbacks** | `rolling-updates-and-rollbacks` | How-to | Changing the image; RollingUpdate vs Recreate; maxSurge/maxUnavailable (stepped diagram); rollout status, history, undo; a bad tag stuck mid-rollout. | L15 `rolling-updates-and-rollbacks` | ✅ |

### 7. Services

_A stable name and address in front of changing Pods, and the first project._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 7.1 | **Services** | `services` | How-to | Pod addresses change; a ClusterIP Service: selector, port, targetPort; EndpointSlices; a throwaway Pod and port-forward. | L8 `services-and-networking` | ✅ |
| 7.2 | **Service discovery** | `service-discovery` | Concept | Cluster DNS names; how a Service's virtual address reaches a Pod (kube-proxy, stepped diagram); connection-level balancing. | L8 `services-and-networking` | ✅ |
| 7.3 | **Service types** | `service-types` | Concept | ClusterIP, NodePort, LoadBalancer, ExternalName; headless in one line; LoadBalancer on kind with cloud-provider-kind; why web traffic enters through a Gateway. | L8 `services-and-networking`, L14 `ingress-and-external-access` | ✅ |
| 7.4 | **A Service with no endpoints** | `service-no-endpoints` | Fix it | Selector vs labels, wrong targetPort, Pods not ready, wrong namespace; get endpointslices, describe service, a debug Pod. | L8 `services-and-networking` | ✅ |
| 7.5 | **Project: the café on your cluster** | `project-cafe-on-your-cluster` | Project | Namespace cafe; Deployments and Services for api and web; one kubectl apply -f k8s/; scale, update, roll back; the site through port-forward. | *(new)* | ✅ |

## Track: Running real apps (intermediate)

_Configuration, health checks, resources, the database with storage, more workload types and traffic from outside._

### 8. Configuration

_Settings and passwords that live outside the image._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 8.1 | **ConfigMaps** | `configmaps` | How-to | Settings as environment variables and files; what happens when one changes; subPath; immutable ConfigMaps. | L10 `configmaps-and-secrets` | ✅ |
| 8.2 | **Secrets** | `secrets` | How-to | The database password; kubectl create secret generic; base64 is not encryption; who can read Secrets; encryption at rest; keeping them out of Git. | L10 `configmaps-and-secrets` | ✅ |

### 9. Health checks

_How Kubernetes knows a Pod is alive and ready, and how Pods stop without dropping orders._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 9.1 | **Probes** | `probes` | Concept | Liveness, readiness, startup and what each failure does; httpGet, tcpSocket, exec, grpc; timing fields. | L12 `health-checks-and-probes` | ✅ |
| 9.2 | **Probe design** | `probe-design` | How-to | Probes for the café: readiness may check the database, liveness must not; a startup probe; probe failures in describe. | L12 `health-checks-and-probes` | ✅ |
| 9.3 | **Pod termination** | `pod-termination` | Concept | Removed from the Service and SIGTERM at the same time, grace period, SIGKILL (stepped diagram); terminationGracePeriodSeconds, preStop; deploys without dropped orders. | *(new)* | ✅ |

### 10. Resources

_CPU and memory: what Pods ask for, what they may use, and what happens when a node runs short._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 10.1 | **Requests and limits** | `requests-and-limits` | Concept | CPU and memory units; requests for scheduling, limits as the ceiling; throttling vs OOM kill; in-place resize (stable since 1.35). | L13 `resource-management` | ⬜ |
| 10.2 | **QoS classes and eviction** | `qos-and-eviction` | Concept | Guaranteed, Burstable, BestEffort; which Pods go first when a node runs short; eviction vs OOM kill. | L13 `resource-management` | ⬜ |
| 10.3 | **Quotas and defaults** | `quotas-and-defaults` | How-to | A LimitRange with defaults for cafe, a ResourceQuota with caps; what someone over the quota sees. | L13 `resource-management` | ⬜ |
| 10.4 | **A container that keeps restarting** | `container-keeps-restarting` | Fix it | OOMKilled and exit code 137, a liveness probe failing under load, CrashLoopBackOff; describe Last State, logs --previous, events. | *(new)* | ⬜ |

### 11. Storage

_Files that outlive a container, shared between containers, and the café's database._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 11.1 | **Volumes** | `volumes` | Concept | Container files vanish on restart; emptyDir, configMap and secret volumes, hostPath and why to avoid it; volumeMounts. | L11 `volumes-and-persistent-storage` | ⬜ |
| 11.2 | **Init and sidecar containers** | `init-and-sidecar-containers` | Concept | Init containers run first; sidecar containers (restartPolicy: Always, stable since 1.33) start before and stop after the app; a log sidecar sharing an emptyDir. | L4 `pods` | ⬜ |
| 11.3 | **Persistent volumes** | `persistent-volumes` | How-to | PV, PVC, StorageClass; dynamic provisioning on kind; access modes, reclaim policy; PostgreSQL with a claim; what survives which delete. | L11 `volumes-and-persistent-storage` | ⬜ |
| 11.4 | **StatefulSets** | `statefulsets` | How-to | PostgreSQL as a StatefulSet: stable names, headless Service, volumeClaimTemplates, ordered start; why running databases yourself is hard. | L16 `statefulsets-and-daemonsets` | ⬜ |

### 12. Workloads

_Work that runs to completion, on a schedule, or once on every node._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 12.1 | **Jobs** | `jobs` | How-to | The database migration as a Job; completions, parallelism, backoffLimit, activeDeadlineSeconds, ttlSecondsAfterFinished; kubectl wait. | L19 `jobs-and-cronjobs` | ⬜ |
| 12.2 | **CronJobs** | `cronjobs` | How-to | The nightly sales report; schedule syntax, timeZone (stable since 1.27), concurrencyPolicy, history limits, missed runs; kubectl create job --from. | L19 `jobs-and-cronjobs` | ⬜ |
| 12.3 | **DaemonSets** | `daemonsets` | How-to | One Pod per node (a log collector); the control-plane taint; update strategy. | L16 `statefulsets-and-daemonsets` | ⬜ |

### 13. Traffic from outside

_Getting customers' requests into the cluster by name, and the whole café on Kubernetes._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 13.1 | **Ingress** | `ingress` | Concept | Ingress rules plus a controller; host and path routing; TLS; ingressClassName; ingress-nginx retired in March 2026; new features go to Gateway API. | L14 `ingress-and-external-access` | ⬜ |
| 13.2 | **Gateway API** | `gateway-api` | Concept | GatewayClass, Gateway, HTTPRoute and who owns each; what it fixes compared with Ingress; implementations. | L14 `ingress-and-external-access` | ⬜ |
| 13.3 | **HTTP routing** | `http-routing` | How-to | cloud-provider-kind's Gateway API support; a Gateway and HTTPRoutes for the café; host names; TLS from a Secret; a canary with weighted backendRefs. | L14 `ingress-and-external-access` | ⬜ |
| 13.4 | **Project: the whole café on Kubernetes** | `project-whole-cafe` | Project | Web, API and PostgreSQL with storage and a Secret, a ConfigMap, probes, resources, a migration Job, the nightly report, a Gateway route; a rolling update with no failed orders. | *(new)* | ⬜ |

## Track: Kubernetes in production (advanced)

_Deep dives, picked as you need them: security, scheduling, scaling, packaging and delivery, observability, extending Kubernetes and running clusters._

### 14. Security

_Who may do what in the cluster, what Pods may do, and which Pods may talk to which._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 14.1 | **Authentication and kubeconfig** | `authentication-and-kubeconfig` | Concept | The kubeconfig file and switching contexts safely; certificates, tokens, OIDC; service accounts and their tokens. | L5 `kubectl-and-clusters`, L17 `rbac-and-security` | ⬜ |
| 14.2 | **RBAC** | `rbac` | How-to | Role, ClusterRole, RoleBinding, ClusterRoleBinding; read-only access for the kitchen team; a service account for the report job; kubectl auth can-i. | L17 `rbac-and-security` | ⬜ |
| 14.3 | **Pod security** | `pod-security` | How-to | securityContext for the café API; Pod Security Standards and the restricted label; PodSecurityPolicy removed in 1.25. | L22 `network-policies-and-pod-security` | ⬜ |
| 14.4 | **Network policies** | `network-policies` | How-to | Default allow; default-deny, then web → API → database; DNS egress; enforcement depends on the network plugin (kind since v0.24). | L22 `network-policies-and-pod-security` | ⬜ |
| 14.5 | **Admission control** | `admission-control` | Concept | What happens after authorization (stepped diagram); built-in admission; ValidatingAdmissionPolicy with CEL (stable since 1.30); webhooks and policy engines. | *(new)* | ⬜ |

### 15. Scheduling

_Which node a Pod lands on, keeping copies apart, and taking nodes out for maintenance._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 15.1 | **Node selection** | `node-selection` | Concept | Filter then score; nodeSelector, node affinity; taints and tolerations; the database on the node with the fast disk. | *(new)* | ⬜ |
| 15.2 | **Spreading Pods** | `spreading-pods` | How-to | Pod anti-affinity and topology spread constraints; zones in managed clusters; priority classes in brief. | *(new)* | ⬜ |
| 15.3 | **Node maintenance** | `node-maintenance` | How-to | cordon, drain, uncordon on kind; PodDisruptionBudgets; what a drain does to a bare Pod. | *(new)* | ⬜ |

### 16. Autoscaling

_More Pods and more nodes for the lunch rush, and fewer afterwards._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 16.1 | **Horizontal Pod Autoscaler** | `horizontal-pod-autoscaler` | How-to | metrics-server on kind; an autoscaling/v2 HPA for the API; a lunch-rush load; kubectl get hpa --watch; scale-down stabilization; why requests must be set. | L18 `autoscaling` | ⬜ |
| 16.2 | **Vertical and cluster autoscaling** | `vertical-and-cluster-autoscaling` | Concept | VerticalPodAutoscaler and in-place resize; Cluster Autoscaler and Karpenter; how the three work together. | L18 `autoscaling` | ⬜ |

### 17. Packaging and delivery

_One set of manifests for every environment, charts, and Git as the source of truth._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 17.1 | **Kustomize** | `kustomize` | How-to | A base and overlays for dev and prod; configMapGenerator and hashed names; kubectl apply -k, kubectl kustomize. | *(new)* | ⬜ |
| 17.2 | **Helm** | `helm` | How-to | Charts, releases, values; installing a chart from an OCI registry; upgrade, rollback, uninstall; Helm 4 and what changed from Helm 3. | L20 `helm-and-packaging` | ⬜ |
| 17.3 | **Helm charts** | `helm-charts` | How-to | A chart for the café: Chart.yaml, templates, values.yaml; helm template, helm lint; when Kustomize is enough. | L20 `helm-and-packaging` | ⬜ |
| 17.4 | **GitOps** | `gitops` | Concept | Git as the source of truth; Argo CD and Flux keep the cluster equal to a repository; from image build to sync; drift. | *(new)* | ⬜ |

### 18. Observability

_Seeing what the café's Pods and the cluster are doing, and finding out why something broke._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 18.1 | **Logs and events** | `logs-and-events` | How-to | kubectl logs flags, kubectl events; logs on a node and their rotation; cluster-wide logging with a DaemonSet collector. | L21 `observability` | ⬜ |
| 18.2 | **Metrics** | `metrics` | Concept | metrics-server and kubectl top; Prometheus scraping the API's /metrics; the control plane's metrics; traces in one paragraph. | L21 `observability` | ⬜ |
| 18.3 | **Debugging** | `debugging` | How-to | From symptom to cause: describe, events, logs, exec, kubectl debug with an ephemeral container (stable since 1.25), debugging a node. | L21 `observability` | ⬜ |

### 19. Extending Kubernetes

_New kinds of objects, and controllers that run complex apps for you._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 19.1 | **Custom resources** | `custom-resources` | Concept | CustomResourceDefinitions (a Backup resource for the café's database); schema validation; kubectl get works for them; a CRD alone does nothing. | L23 `custom-resources-and-operators` | ⬜ |
| 19.2 | **Operators** | `operators` | Concept | A custom controller that runs an app like a human operator; the reconcile loop (stepped diagram); a PostgreSQL operator in brief; how to judge one. | L23 `custom-resources-and-operators` | ⬜ |

### 20. Cluster operations

_Clusters someone else runs for you, and keeping any cluster up to date._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 20.1 | **Managed Kubernetes** | `managed-kubernetes` | Concept | What EKS, GKE and AKS run for you and what stays yours; node pools; shared responsibility; what drives the bill. | *(new)* | ⬜ |
| 20.2 | **Versions and upgrades** | `versions-and-upgrades` | Concept | Three releases a year and about 14 months of patches; version skew; deprecated and removed APIs; upgrade order. | *(new)* | ⬜ |

### 21. Final project

_Everything together: the café, secured, scaled and shipped._

| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |
|---|---|---|---|---|---|---|
| 21.1 | **Project: the café in production** | `production-capstone` | Project | Pod Security restricted, RBAC, network policies, Kustomize overlays, an HPA and a PodDisruptionBudget, a Gateway with TLS, probes and resources, logs and metrics; a release drill. | L24 `production-capstone` | ⬜ |

**64 lessons**, 27 written.
