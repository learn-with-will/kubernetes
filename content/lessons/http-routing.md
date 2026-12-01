---
slug: http-routing
title: "HTTP routing"
topic: traffic-from-outside
kind: task
summary: "Put the café behind a Gateway on kind: cloud-provider-kind, an HTTPS listener with a certificate, HTTP-to-HTTPS redirects, and a canary with weighted backends."
goal: "Create a Gateway with HTTP and HTTPS listeners, route the café's host to its website, redirect HTTP to HTTPS, and send a share of visitors to a new version."
requires: [gateway-api, service-types, secrets]
api: ["HTTPRoute", "RequestRedirect", "weight"]
tags: [gateway-api, https, tls, canary]
related: [gateway-api, ingress, project-whole-cafe]
---
## Why you need it

> **Key idea:** customers should reach the café by **name**, over **HTTPS**.

Lesson 13.2 explained the pieces. Now the café gets its front door: `https://cafe.localhost` on your
computer, served by a Gateway, encrypted with a certificate, with plain HTTP redirected to HTTPS. And when
the website's next version is ready, one in ten visitors gets it first.

The routing stays simple on purpose: the Gateway sends every request for the café's host to the website,
and the website's nginx keeps forwarding `/api/` to the API (lesson 3.3). cloud-provider-kind's source
shows it doesn't implement the path-rewriting filter, so the website keeps that job.

## Try it

**Step 1. Start cloud-provider-kind**, as in lesson 7.3: in its own terminal (on Windows one opened with
**Run as administrator**; on macOS and WSL2 with `sudo`), and leave it running. Then check its class:

```bash
kubectl get gatewayclass
```

You should see `cloud-provider-kind`. If not, the program isn't running.

**Step 2. A certificate.** Real sites get certificates from an authority; for practice, make a
self-signed one for `cafe.localhost` with `openssl` (included with Git for Windows; usually installed on
macOS and Linux) and store it as a TLS Secret:

```bash
openssl req -x509 -newkey rsa:2048 -nodes -keyout tls.key -out tls.crt -days 365 -subj "/CN=cafe.localhost" -addext "subjectAltName=DNS:cafe.localhost"
kubectl create secret tls cafe-tls --cert=tls.crt --key=tls.key -n cafe
```

In Git Bash on Windows, put `MSYS_NO_PATHCONV=1 ` in front of the `openssl` line, or Git Bash turns
`/CN=...` into a file path and `openssl` fails. The Secret's type is `kubernetes.io/tls`. Keep `tls.key`
out of Git, like every secret (lesson 8.2).

**Step 3. The Gateway**, with one listener per protocol:

```yaml
# k8s/gateway.yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: cafe-gateway
  namespace: cafe
spec:
  gatewayClassName: cloud-provider-kind
  listeners:
    - name: http
      protocol: HTTP
      port: 80
      hostname: cafe.localhost
    - name: https
      protocol: HTTPS
      port: 443
      hostname: cafe.localhost
      tls:
        mode: Terminate
        certificateRefs:
          - name: cafe-tls
```

`mode: Terminate` means the Gateway decrypts HTTPS and talks plain HTTP to the website inside the cluster.

**Step 4. Route HTTPS to the website, redirect HTTP.** `sectionName` attaches each route to one listener:

```yaml
# k8s/routes.yaml (part 1 of 2)
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: cafe-web
  namespace: cafe
spec:
  parentRefs:
    - name: cafe-gateway
      sectionName: https
  hostnames:
    - cafe.localhost
  rules:
    - backendRefs:
        - name: cafe-web
          port: 80
```

```yaml
# k8s/routes.yaml (part 2 of 2)
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: cafe-https-redirect
  namespace: cafe
spec:
  parentRefs:
    - name: cafe-gateway
      sectionName: http
  hostnames:
    - cafe.localhost
  rules:
    - filters:
        - type: RequestRedirect
          requestRedirect:
            scheme: https
            statusCode: 301
```

A rule with no `matches` applies to every path.

**Step 5. Apply and find the address.**

```bash
kubectl apply -f k8s/gateway.yaml -f k8s/routes.yaml
kubectl get gateway -n cafe
```

The columns, as in cloud-provider-kind's README: `NAME`, `CLASS`, `ADDRESS`, `PROGRAMMED`, `AGE`. Wait for
`PROGRAMMED` to say `True` and an `ADDRESS` to appear. On Linux, that address works directly. On Windows
and macOS, use the `localhost` port that `docker ps` shows for the `kindccm-` container mapped to port 443
(lesson 7.3), and open `https://cafe.localhost:<that port>` in a browser. Names ending in `.localhost`
are reserved for your own computer, and common browsers resolve them there.
Accept the warning about the self-signed certificate, and the café's
menu appears.

**Step 6. A canary.** Build the next website version (change the page's heading, say), load it as
`cafe-web:1.1`, and run it beside the current one as a Deployment and a Service both called
`cafe-web-next` (copy lesson 7.5's two files and rename). Then give the HTTPS route two weighted backends:

```yaml
# k8s/routes.yaml (part)
      backendRefs:
        - name: cafe-web
          port: 80
          weight: 90
        - name: cafe-web-next
          port: 80
          weight: 10
```

About one request in ten now goes to the new version. When it looks good, shift the weights to 50/50,
then 0/100; to back out, set `cafe-web-next` to 0. No Pods restart: only the route changes.

> **You might think:** a canary needs two clusters or a special tool.
>
> **Actually:** two Services and two weights on one HTTPRoute are enough, and the weights are a
> standard Gateway API field.

## Common mistakes

- **cloud-provider-kind not running.** The Gateway stays without an address and `PROGRAMMED` isn't `True`.
- **The wrong `sectionName`.** The redirect attached to the HTTPS listener would redirect forever.
- **Opening `https://localhost:<port>` instead of `cafe.localhost`.** The listener only serves
  `cafe.localhost`.
- **Committing `tls.key`.** It's the certificate's secret half.

## Recap

- cloud-provider-kind provides the `cloud-provider-kind` GatewayClass on kind; keep it running.
- A Gateway has listeners: port, protocol, host name, and for HTTPS a TLS Secret (`mode: Terminate`).
- HTTPRoutes attach to a listener with `parentRefs` and `sectionName`, and send traffic to Services.
- A `RequestRedirect` filter sends HTTP to HTTPS.
- Weighted `backendRefs` split traffic for a canary, without restarting anything.

**You now have the café behind a real front door.** Next, lesson 13.4 puts all of Track 2 together in one
project.
