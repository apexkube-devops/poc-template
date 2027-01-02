# poc-template

Starter for proof-of-concept apps in `apexkube-devops`: a FastAPI API with a simple
web page, tests, a container image, and a pipeline that deploys to the homelab
cluster at `http://<app>.lab.apexkube.xyz/` on every push to `main`.

The design and decisions are in the plan: [poc-platform/docs/PLAN.md](https://github.com/apexkube-devops/poc-platform/blob/main/docs/PLAN.md).

## Start a new POC

1. On this repo, click **Use this template → Create a new repository** in
   `apexkube-devops`. The repo name becomes the app name, namespace and hostname:
   lowercase letters, digits and `-`, at most 32 characters.
2. Rename the project to the repo name: open **Actions → init → Run workflow**. (It
   also runs by itself on your first push to `main`, because GitHub doesn't run
   workflows for the commit that creates the repo.)
3. Run **onboard-app** in `apexkube-devops/platform-admin` with the app name and
   repo. Until then, the pipeline lints and tests but skips the deploy.
4. If the app needs secrets, store them in Vault and switch on the `vault-secret`
   component in `deploy/kustomization.yaml`:
   ```bash
   vault kv put secret/k8s/<app>/app API_KEY=-
   ```
5. Push to `main`. **Actions → pipeline** builds, deploys and shows the URL in the
   run summary.
6. When you're done with it, run **offboard-app** and archive the repo.

## Work on it locally

Everything runs in `.venv`, never the system Python.

```bash
make install    # create .venv and install the app with dev tools
make run        # http://127.0.0.1:8080 with reload
make test       # ruff, mypy, pytest
make image-run  # build the container and run it on :8080
```

Settings come from environment variables, then `.env` (copy `.env.example`).
`docker compose up` runs the image too; add `--profile ollama` for a local Ollama.

## What's here

```
src/app/main.py         FastAPI app: / (web page), /api/*, /version, /healthz
src/app/config.py       settings from env vars and .env
src/app/static/         the web page (plain HTML/JS, no build step)
tests/                  pytest
Dockerfile              python:3.13-slim, non-root UID 10001, port 8080
deploy/base/            Deployment, Service, HTTPRoute (all named "app")
deploy/components/      opt-in: vault-secret, configmap, cronjob, pvc
deploy/kustomization.yaml  what gets deployed; switch components on here
.github/workflows/      pipeline.yml (calls poc-platform), init.yml
```

## Rules the cluster enforces

| Rule | Why |
|---|---|
| Listen on port 8080 and answer `GET /healthz` | the Service and probes use them |
| Run as a numeric non-root user | the namespace's pod security settings |
| Build for linux/amd64 | the nodes are x86_64 |
| No `namespace:` in manifests | the deploy token only works in the app's namespace |
| 1 CPU / 1 GiB requested, 2 CPU / 2 GiB limit, 10 pods per namespace | namespace quota |

The site is plain HTTP on the LAN. `*.lab.apexkube.xyz` already points at the Gateway
(`192.168.2.240`), so it answers from inside the network only. Without DNS, test with
`curl -H 'Host: <app>.lab.apexkube.xyz' http://192.168.2.240/`.

## Rolling back

Revert the bad commit and push. For a quick fix, `kubectl -n <app> rollout undo
deploy/app` works too, but the next push redeploys `main`.
