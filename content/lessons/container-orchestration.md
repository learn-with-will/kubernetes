---
slug: container-orchestration
title: "Container orchestration"
topic: kubernetes-basics
kind: concept
summary: "Why the café's containers outgrow one server, what an orchestrator does instead of a person, and the idea at the heart of Kubernetes: desired state."
goal: "Describe what goes wrong when containers run on one server by hand, say what container orchestration does, and explain desired state and reconciliation."
requires: []
tags: [orchestration, desired-state, reconciliation, foundations]
related: [kubernetes, containers-and-images, nodes]
---
## Why you need it

> **Key idea:** containers solve "it works on my machine"; they don't solve "my **machine** died".

> **Container:** an app packaged with everything it needs, running isolated from the rest of the
> computer. It starts from a **container image**, the package itself. Lesson 1.3 recaps both.

The Corner Café takes orders online. At the end of the Docker course its ordering app runs as three
containers on one server: `web` (nginx serving the menu page), `api` (the Node.js order API) and
`db` (PostgreSQL). One command starts them all, and every developer's laptop runs exactly the same
images. That part works.

Then the café opens a second shop, and the trouble starts:

- **The server dies at 12:15.** A disk fails during the lunch rush. Every container was on that one
  machine, so the whole ordering app is down until someone builds a new server.
- **A container crashes at night.** The API runs out of memory at 2 a.m. The restart policy brings
  it back a few times, then nobody looks at it until the morning.
- **Lunch needs more than one machine.** The API could run in five copies, but one server only has
  so much memory, and putting copies on several servers means choosing machines by hand.
- **Updates are a ritual.** Every new version means logging in, pulling the image, stopping the old
  container, starting the new one, and hoping nothing breaks in between.

None of this is about building images. It's about **running** them: on many machines, all the time,
with nobody watching.

## Container orchestration

> **Key idea:** an orchestrator does the **operator's job** in software, around the clock.

> **Container orchestration:** running containers across a group of machines automatically:
> deciding where each one runs, restarting or replacing the ones that fail, changing the number of
> copies, connecting them over the network and updating them without stopping the service.

Look at the jobs a person would do for the café, and what an orchestrator does instead:

| A person would... | An orchestrator... |
|---|---|
| pick a server with free memory | places each container on a suitable machine |
| notice a crash and restart it | restarts or replaces it, even at 2 a.m. |
| rebuild a dead server's containers | starts them again on the machines still running |
| start more copies before lunch | changes the number of copies, by hand or automatically |
| swap versions one by one | replaces old copies with new ones a few at a time |

The machines are grouped into a **cluster**: a set of computers that the orchestrator treats as one
big pool to run containers on. You stop thinking "the API runs on server 2" and start thinking "the
API runs on the cluster, in three copies".

Kubernetes is the orchestrator this course is about. Lesson 1.2 introduces it properly; this
lesson is about the idea it is built on.

## Desired state

> **Key idea:** you describe **what** you want; the system works out how to get there.

There are two ways to tell a system what to do.

**Step by step.** "Log in to server 2. Pull `cafe-api:1.1`. Stop the old container. Start the new
one." Each command is an action. If server 2 is down, or a step fails halfway, you are left with a
half-done change, and the commands don't say what the result should have been.

**Describe the result.** "There should be three copies of `cafe-api:1.1` running." That sentence is
a **desired state**: what the world should look like, not how to get there. It stays true and
useful even when things change: if a machine fails, the description still says three copies, so
the system knows exactly what to put back.

Kubernetes works the second way. You write the desired state down in a file (chapter 5 shows the
format) and hand it to the cluster. The Kubernetes docs call this **declarative configuration**:
you declare the result, and Kubernetes takes care of the actions.

> **You might think:** Kubernetes runs your commands in order, like a script.
>
> **Actually:** the docs say Kubernetes is made of independent control processes that "continuously
> drive the current state towards the provided desired state". It doesn't matter how the cluster
> got where it is; each part keeps fixing the difference.

## Reconciliation

> **Key idea:** a control loop **compares** what you want with what is, again and again.

The docs explain the idea with a thermostat. When you set the temperature, you tell the thermostat
your desired state. The room's actual temperature is the current state. The thermostat keeps
switching the heating on or off to bring the two closer together.

Kubernetes is full of loops like that, called **controllers**. Each one watches one kind of thing,
compares the desired state with the current state, and acts on the difference. Doing that is
called **reconciliation**. Here is one round, for the café's API:

```sequence
@steps
actor you: You | the café's team @amber
actor loop: Control loop | inside the cluster @primary
actor run: Running copies | of cafe-api @neutral
you -> loop: desired state: 3 copies of cafe-api
= You say what you want once. You don't say how to do it.
loop -> run: start 3 copies
= The loop sees 0 running and 3 wanted, so it starts three.
note run: a machine fails: 2 copies left
= Nobody tells the loop. It only needs to keep looking.
loop -> run: start 1 more copy
= On its next check it sees 2 where 3 are wanted, and starts one on a healthy machine.
```

Notice what happened in the last step: no person was involved, no alert was needed, and nobody
wrote a "what to do when a server dies" script. The same rule, "keep the current state equal to the
desired state", covers the crash at 2 a.m., the dead server and the extra copies for lunch. Even an
update is just a new desired state: "three copies of version 1.1 instead of 1.0".

## Common mistakes

- **Thinking orchestration replaces containers.** It builds on them. You still build images
  exactly as in the Docker course; the orchestrator decides where and how many run.
- **Expecting one server to become reliable.** An orchestrator can only move work between machines
  it has. A cluster of one machine still goes down with that machine.
- **Reaching for step-by-step commands.** Logging in to a machine to fix a container by hand fights
  the control loops: they will put things back the way the desired state says. Change the desired
  state instead.

## Recap

- Containers make an app run the same everywhere; they don't keep it running.
- Container orchestration places, restarts, replaces, scales and updates containers across a
  cluster of machines.
- A desired state describes the result you want, not the steps to get there.
- Controllers compare desired and current state and act on the difference: reconciliation.
- Crashes, dead machines, scaling and updates are all handled by the same rule.

**You now know what problem an orchestrator solves and the idea it runs on.** Next, lesson 1.2
introduces Kubernetes itself: what it is, where it came from, and what it leaves to you.
