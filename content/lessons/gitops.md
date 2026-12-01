---
slug: gitops
title: "GitOps"
topic: packaging-and-delivery
kind: concept
summary: "Let Git, not people, change the cluster: the four GitOps principles, agents such as Argo CD and Flux, the path from commit to Pod, and drift."
goal: "State the four GitOps principles, explain how a pull-based agent keeps a cluster equal to a repository, trace a release from commit to Pod, and handle drift."
requires: [kustomize, helm, rbac]
api: ["Argo CD", "Flux", "kubectl diff"]
tags: [gitops, delivery, argo-cd, flux]
related: [kustomize, helm, versions-and-upgrades]
---
## Why you need it

> **Key idea:** if the cluster should match Git, let a **program** make it match.

The café's manifests live in Git, but people still run `kubectl apply` and `helm upgrade` from their
laptops. That leaves gaps: someone applies from an old branch, someone runs `kubectl scale` during an
incident and forgets it, and nobody can say for sure whether production matches the repository.
Everyone who deploys also needs write access to the cluster (lesson 14.2).

**GitOps** closes those gaps: a program inside the cluster reads the desired state from Git and keeps
applying it. People change Git; the program changes the cluster.

## The principles

> **Key idea:** declarative, versioned, **pulled**, continuously **reconciled**.

The OpenGitOps project, a CNCF effort to define the term, states four principles. The desired state of a
system managed this way must be:

1. **Declarative**: expressed as a description of the result, not as steps (lesson 1.1).
2. **Versioned and immutable**: stored in a way that keeps a complete version history, such as Git.
3. **Pulled automatically**: software agents fetch it from the source.
4. **Continuously reconciled**: agents keep observing the actual state and try to apply the desired state.

The third principle is the one that changes the architecture. The OpenGitOps glossary explains why: the
agent must be able to read the desired state "at _any_ time", not only when a pipeline pushes a change, so
that reconciliation can happen continuously. It's Kubernetes's own control loop (lesson 1.1), applied to the
whole repository.

## Agents

> **Key idea:** an agent in the cluster **watches a repository** and applies it.

The two widely used agents are CNCF projects:

- **Argo CD**, in its own words "a declarative GitOps continuous delivery tool for Kubernetes", with a web
  interface showing each application's sync status;
- **Flux**, "a tool for keeping Kubernetes clusters in sync with sources of configuration", built from a set
  of small controllers.

Both understand plain manifests, Kustomize overlays (lesson 17.1) and Helm charts (lesson 17.2). You tell
the agent which repository, branch and folder belong to which cluster and namespace; it does the rest. How
to install and configure each is in their own documentation; the ideas are the same.

## From commit to Pod

> **Key idea:** CI builds the **image**; GitOps delivers the **manifest**.

```sequence
@steps
actor ci: CI pipeline | builds and tests @neutral
actor git: Git repository | manifests @primary
actor agent: GitOps agent | in the cluster @amber
note ci: a code change: build cafe-api:2.2, test it, push it to the registry
= Continuous integration produces a tested image, as in the Docker and CI/CD courses.
ci -> git: change the image tag in the prod overlay to 2.2
= A commit, often through a pull request that a person reviews and merges.
agent -> git: pull: anything new?
= The agent checks the repository regularly, or is notified.
note agent: kubectl-style apply of the new desired state
= It applies the change; Kubernetes starts a rolling update (lesson 6.2).
```

Rolling back is a Git revert: the agent applies the previous version. The history of the cluster is the
history of the repository: who changed what, when, reviewed by whom.

The CI pipeline no longer needs credentials for the cluster at all; only the agent, inside the cluster,
changes it. The portal's CI/CD Pipelines course covers the pipeline side.

## Drift

> **Key idea:** **drift** is any difference between the cluster and Git.

The OpenGitOps glossary defines **drift** as a system's actual state moving away from the desired state.
Someone's `kubectl edit` during an incident is drift. An agent detects it and, depending on its settings,
reports it or puts the cluster back. Either way, the fix belongs in Git: change the repository, and let the
agent apply it.

That changes how people work on the café's cluster:

- **Read access for people** is normal; write access is for emergencies and for the agent.
- **`kubectl diff`** (lesson 5.2) is what the agent effectively does all the time.
- **Secrets** still don't belong in Git as plain manifests (lesson 8.2). GitOps setups use external secret
  stores or encrypt Secrets before committing them.

> **You might think:** GitOps is just a pipeline that runs `kubectl apply` after every commit.
>
> **Actually:** a push pipeline acts only when it's triggered. A GitOps agent compares continuously, so it
> also notices and repairs changes that never went through Git.

## Common mistakes

- **Hot-fixing the cluster and not Git.** The agent undoes the fix or reports drift; commit the change.
- **Plain Secrets in the repository.** Base64 is not encryption.
- **One giant repository folder for every environment.** Keep overlays per environment, so a dev change
  can't reach production by accident.
- **No review on the production branch.** A merge is a deployment.

## Recap

- GitOps: desired state that is declarative, versioned, pulled automatically and continuously reconciled.
- An agent in the cluster (Argo CD or Flux) watches a repository and applies it.
- CI builds and pushes images; a commit changes the manifest; the agent rolls it out.
- Rollback is a Git revert; the repository is the cluster's history.
- Drift is a difference from Git; fix it in Git, not in the cluster.

**You now know how to deliver the café through Git.** Next, chapter 18 watches the café run, starting with
lesson 18.1: logs and events.
