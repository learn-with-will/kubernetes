---
slug: cafe-images
title: "The café's images"
topic: first-cluster
kind: task
summary: "Build the café's order API and website images and load them into the kind cluster, which keeps its own image store, separate from Docker's."
goal: "Build cafe-api:1.0 and cafe-web:1.0, load them into the cafe cluster with kind load docker-image, check they arrived, and fix a failed load."
requires: [local-clusters, containers-and-images]
api: ["kind load docker-image", "docker build", "crictl images"]
tags: [images, kind, docker-build, image-pull-policy]
related: [pods, containers-and-images, local-clusters]
---
## Why you need it

> **Key idea:** the cluster's nodes have their **own** image store.

The café cluster is running, but it has nothing of the café's to run. The order API and the website
exist as images only if you build them, and an image you build with Docker lands in Docker's image
store on your computer.

The kind nodes don't look there. Lesson 1.3 explained why: each node's container runtime has its own
image store, and images built by Docker are not visible to it. In real clusters, images reach the
nodes through a registry. For a local kind cluster there is a shortcut, and this lesson uses it.

If you finished the Docker course, you already have the API's files; this lesson repeats them so
everyone starts from the same place.

## The order API

> **Key idea:** the API is a tiny Node.js server with **three** routes.

Create a folder `cafe-api` with these files. The server answers `GET /menu` with the menu as JSON,
`GET /health` with `ok`, and stops cleanly when asked to:

```javascript
// cafe-api/server.js (part 1 of 2)
const http = require("node:http");

const port = Number(process.env.PORT ?? 3000);
const menu = [
  { id: "latte", name: "Latte", price: 3.5 },
  { id: "scone", name: "Scone", price: 2.8 },
  { id: "tea", name: "Tea", price: 2.2 },
];

const server = http.createServer((req, res) => {
  if (req.method === "GET" && req.url === "/menu") {
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify(menu));
  } else if (req.method === "GET" && req.url === "/health") {
    res.writeHead(200, { "content-type": "text/plain" });
    res.end("ok");
  } else {
    res.writeHead(404).end();
  }
});
```

```javascript
// cafe-api/server.js (part 2 of 2)
server.listen(port, () => console.log(`Order API listening on port ${port}`));

process.on("SIGTERM", () => {
  console.log("SIGTERM received, closing the server");
  server.close(() => process.exit(0));
});
```

The `SIGTERM` handler matters on Kubernetes too: lesson 9.3 shows that Kubernetes sends `SIGTERM`
before it stops a container.

Next, `package.json`. Then run `npm install` once in the folder: with no dependencies, it only
creates `package-lock.json`, which `npm ci` in the Dockerfile needs.

```json
// cafe-api/package.json
{
  "name": "cafe-api",
  "version": "1.0.0",
  "private": true,
  "main": "server.js",
  "scripts": {
    "start": "node server.js"
  }
}
```

And the Dockerfile, exactly as at the end of the Docker course's chapter 5:

```docker
# cafe-api/Dockerfile
ARG NODE_VERSION=26
FROM node:${NODE_VERSION}-slim
ENV NODE_ENV=production
ENV PORT=3000
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY server.js ./
EXPOSE 3000
CMD ["node", "server.js"]
```

## The website

> **Key idea:** nginx serves the page and **forwards** `/api/` to the API.

Create a folder `cafe-web` with a page, an nginx configuration and a Dockerfile. The page is the
Docker course's: it loads `/api/menu` and lists the items.

```html
<!-- cafe-web/site/index.html -->
<!doctype html>
<html lang="en">
  <head><meta charset="utf-8"><title>Corner Café</title></head>
  <body>
    <h1>Corner Café</h1>
    <ul id="menu"></ul>
    <script>
      fetch("/api/menu").then((r) => r.json()).then((items) => {
        document.getElementById("menu").innerHTML =
          items.map((i) => `<li>${i.name}: ${i.price}</li>`).join("");
      });
    </script>
  </body>
</html>
```

```nginx
# cafe-web/default.conf
server {
  listen 80;

  location / {
    root /usr/share/nginx/html;
  }

  location /api/ {
    proxy_pass http://cafe-api/;
  }
}
```

One change from the Docker course: `proxy_pass` points at `cafe-api`, the name the API will have
inside the cluster once chapter 7 gives it a **Service** (a fixed name and address for a group of
Pods). The trailing `/` drops the `/api` prefix, so `/api/menu` reaches the API as `/menu`.

```docker
# cafe-web/Dockerfile
FROM nginx:1.30
COPY default.conf /etc/nginx/conf.d/default.conf
COPY site/ /usr/share/nginx/html/
```

## Try it

**Step 1. Build both images** with a version tag, never `latest`:

```bash
docker build -t cafe-api:1.0 cafe-api
docker build -t cafe-web:1.0 cafe-web
```

**Step 2. Load them into the cluster.**

```bash
kind load docker-image cafe-api:1.0 cafe-web:1.0 --name cafe
```

`--name cafe` is needed because the cluster isn't called `kind` (lesson 3.1). kind copies both
images into every node of the cluster.

**Step 3. Check they arrived.** kind's docs show how to list a node's images with `crictl`, a
command-line tool for CRI runtimes that is installed in kind's nodes:

```bash
docker exec -it cafe-worker crictl images
```

Both `cafe-api` and `cafe-web` should be in the list, with the tag `1.0`.

**Step 4. If loading fails.** kind's known issues describe one failure: when Docker uses the
containerd image store, `kind load docker-image` can stop with an error containing `ctr: content
digest sha256:...: not found`. The targeted workaround saves only the platform the nodes need and
loads the archive instead (on an Arm computer, use `linux/arm64`):

```bash
docker image save --platform linux/amd64 --output cafe-api.tar cafe-api:1.0
kind load image-archive cafe-api.tar --name cafe
```

## Image pull policy

> **Key idea:** with a version tag, the kubelet **uses** the image that's already there.

When a Pod starts, the kubelet decides whether to pull the image from a registry. The docs give the
defaults when you don't set `imagePullPolicy` yourself:

- a tag that isn't `:latest` (like `1.0`), or a digest: **`IfNotPresent`**, pull only if the image
  isn't on the node already;
- the tag `:latest`, or no tag at all: **`Always`**, ask the registry every time.

That is why the version tag matters here. With `cafe-api:1.0`, the kubelet finds the loaded image
and runs it. With `cafe-api:latest`, it would try to pull from Docker Hub, where no such image
exists, and the Pod would fail to start (lesson 4.3 shows what that looks like).

## Common mistakes

- **Forgetting to load after a rebuild.** Every new build needs a new `kind load`. Give it a new
  tag too (`1.1`), so you always know which version runs.
- **Loading into the wrong cluster.** Without `--name cafe`, kind looks for a cluster called `kind`.
- **Using `latest`.** The default pull policy becomes `Always`, and the local image is ignored.
- **Expecting this on a real cluster.** `kind load` exists only for kind. Real clusters pull from a
  registry (the Docker course's chapter 10).

## Recap

- Images built with Docker are not visible to the cluster's nodes until you move them there.
- `kind load docker-image cafe-api:1.0 cafe-web:1.0 --name cafe` copies them into every node.
- `docker exec -it cafe-worker crictl images` lists a node's images.
- If loading fails with the containerd image store, save one platform and use `kind load
  image-archive`.
- With a version tag the default pull policy is `IfNotPresent`; with `latest` it is `Always`.

**You now have the café's images inside the cluster.** Next, chapter 4 runs the order API in its
first Pod, starting with lesson 4.1.
