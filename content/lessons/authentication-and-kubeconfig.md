---
slug: authentication-and-kubeconfig
title: "Authentication and kubeconfig"
topic: security
kind: concept
summary: "How the API server knows who you are: kubeconfig files and contexts, normal users versus service accounts, and short-lived tokens for the café's Pods."
goal: "Read a kubeconfig file and switch contexts safely, tell normal users from service accounts, give a Pod its own service account, and turn off token mounting."
requires: [kubectl, namespaces, secrets]
api: ["kubectl config use-context", "kubectl auth whoami", "serviceAccountName"]
tags: [authentication, kubeconfig, contexts, service-accounts]
related: [rbac, pod-security, local-clusters]
---
## Why you need it

> **Key idea:** every request carries an **identity**, and the API server checks it first.

Track 3 makes the café production-ready, and security comes first. Before the API server decides
whether a request is allowed (lesson 14.2), it has to know **who** is asking: you with kubectl, the
kitchen team, or a program inside a Pod.

Two everyday questions depend on this. Which cluster is my kubectl talking to right now, and as whom?
And what can a compromised Pod do with the credentials Kubernetes gave it? This lesson answers both.

## kubeconfig

> **Key idea:** a kubeconfig file lists **clusters**, **users** and **contexts** that join them.

kubectl reads its connection settings from a **kubeconfig file**. The docs: by default it's the file
`config` in the `.kube` folder of your home directory; the `KUBECONFIG` environment variable or the
`--kubeconfig` flag can point elsewhere. The file has three lists:

- **clusters**: where each API server is and how to trust its certificate;
- **users**: credentials, such as a client certificate or a token;
- **contexts**: in the docs' words, groups of "cluster, namespace, and user" under one name.

One context is the **current context**, which kubectl uses unless told otherwise. When you created the
café's cluster, kind added an entry to each list, all three named `kind-cafe` (kind's source code names
them `kind-` plus the cluster name), and made it current.

```bash
kubectl config get-contexts
kubectl config use-context kind-cafe
```

`get-contexts` lists all contexts and marks the current one with `*`. On a work computer with a
production cluster in the same file, that star is the difference between an experiment and an outage.

The docs add a warning worth taking seriously: only use kubeconfig files from trusted sources, because
"a specially-crafted kubeconfig file could result in malicious code execution". Inspect one you didn't
create, "much as you would a shell script".

> **You might think:** kubectl remembers which cluster you meant.
>
> **Actually:** it uses the current context, whatever it is. Check it before every risky command, or
> pass `--context` explicitly.

## Normal users

> **Key idea:** Kubernetes **has no user accounts** for people.

The docs: "Kubernetes does not have objects which represent normal user accounts", and normal users
"cannot be added to a cluster through an API call". People are managed outside the cluster, by a company
login service, certificates an administrator hands out, or similar. The API server accepts, for example:

- **client certificates** signed by the cluster's certificate authority; the user name comes from the
  certificate's common name (`CN`), as the docs explain;
- **bearer tokens**, including tokens from an OpenID Connect login provider, common on managed clusters
  (chapter 20).

To see who the API server thinks you are, ask it:

```bash
kubectl auth whoami
```

It prints your user name and groups. Groups matter: permissions are often granted to a group, such as
"everyone in the kitchen team" (lesson 14.2).

## Service accounts

> **Key idea:** **service accounts** are identities for programs, managed by Kubernetes.

Unlike people, service accounts are Kubernetes objects. The docs describe them as namespaced, created by
the API server or through API calls. Every namespace gets one called `default`, and every Pod that doesn't
name another one runs as `default`. The `default` account gets no permissions beyond basic API discovery.

A Pod gets its service account's credentials automatically: since Kubernetes 1.22, the docs say, a
"short-lived, automatically rotating" token, mounted into the container through a projected volume. A
program in the Pod can use it to call the API server. The kubelet rotates the token before it expires.

For the café, two rules follow:

- **Give programs that need the API their own service account**, so their permissions can be specific.
  The nightly report doesn't need the API at all; a future tool that does gets an account like
  `cafe-report`, named in the Pod's `serviceAccountName`.
- **Turn the token off where it isn't needed.** The docs: set `automountServiceAccountToken: false` in
  the Pod spec. The café's API and website never call the Kubernetes API, so a stolen token from them
  would only help an attacker.

```yaml
# k8s/api-deployment.yaml (part)
    spec:
      automountServiceAccountToken: false
```

For a token outside the cluster, `kubectl create token cafe-report -n cafe --duration=10m` asks for a
short-lived one. The docs recommend against long-lived tokens stored in Secrets, which "once disclosed"
stay valid.

## Common mistakes

- **The wrong current context.** Check with `kubectl config get-contexts` before deleting anything.
- **Sharing one admin kubeconfig.** Everyone appears as the same user; give people their own
  credentials.
- **Every Pod with an API token.** Turn mounting off where the app doesn't call the API.
- **Long-lived service account tokens in Secrets.** Prefer short-lived ones.

## Recap

- A kubeconfig file has clusters, users and contexts; the current context decides where kubectl goes.
- kind names its entries `kind-cafe`; `kubectl config use-context` switches.
- Kubernetes has no objects for people; they authenticate with certificates or tokens from outside.
- Service accounts are namespaced identities for Pods; `default` is used unless another is named.
- Pods get short-lived, rotating tokens; `automountServiceAccountToken: false` removes them.

**You now know how Kubernetes identifies people and Pods.** Next, lesson 14.2 decides what each identity
may do: RBAC.
