# poc-template

Starter for proof-of-concept apps in `apexkube-devops`: a FastAPI API with a simple
web page, tests, a container image, and a pipeline that deploys to the homelab
cluster at `http://<app>.lab.apexkube.xyz/` on every push to `main`.

The design and decisions are in the plan: [poc-platform/docs/PLAN.md](https://github.com/apexkube-devops/poc-platform/blob/main/docs/PLAN.md).

## Start a new POC

Five steps. `<app>` below is your repo name.

### 1. Pick a name and create the repo

The repo name becomes the app name, its Kubernetes namespace and its hostname, so it
must be lowercase letters, digits and `-`, start with a letter, and be at most 32
characters (for example `poc-web`).

On GitHub: open this repo, click **Use this template → Create a new repository**,
choose owner `apexkube-devops`, type the name, and pick **Public**.

Or from a terminal:

```bash
gh repo create apexkube-devops/<app> --template apexkube-devops/poc-template --public --clone
cd <app>
```

### 2. Rename the project (init)

The **init** workflow swaps `poc-template` for `<app>` in `pyproject.toml`,
`src/app/config.py`, `.env.example`, `compose.yaml` and this README's title, deletes
`.template-init`, and commits "Rename project to <app>". It runs once and does
nothing after that.

GitHub doesn't run workflows for the commit that creates a repo, so start it yourself:
**Actions → init → Run workflow**, or

```bash
gh workflow run init.yml -R apexkube-devops/<app>
```

(It also runs by itself on your first push to `main`.) Then `git pull` so your clone
has the rename.

### 3. Onboard it (once)

In `apexkube-devops/platform-admin`, open **Actions → onboard-app → Run workflow**
on `main` and fill in:

| Input | Value |
|---|---|
| app | `<app>` |
| repo | `apexkube-devops/<app>` |
| domain | `lab.apexkube.xyz` (the default) |
| rotate_token | leave off (tick it only to issue a new deploy token) |

Or from a terminal:

```bash
gh workflow run onboard-app.yml -R apexkube-devops/platform-admin \
  -f app=<app> -f repo=apexkube-devops/<app>
```

This makes the `<app>` namespace (with its quota and pod security settings), a deploy
token that only works there, the image pull secret, a Vault role that reads
`secret/k8s/<app>/*`, and the repo's `KUBE_TOKEN` and `KUBE_CA` secrets and
`KUBE_NAMESPACE`, `APP_NAME` and `APP_HOSTNAME` variables. It's safe to run again.
Until it has run, the pipeline lints and tests but skips the deploy.

### 4. Deploy

Push to `main`, or open **Actions → pipeline → Run workflow** to deploy what's on
`main` now. The pipeline lints and tests, builds the image to
`ghcr.io/apexkube-devops/<app>`, deploys it, waits for the rollout, checks `/healthz`
through the Service, and puts the URL in the run summary.

Open `http://<app>.lab.apexkube.xyz/`. The `*.lab.apexkube.xyz` DNS record points at the
Gateway (`192.168.2.240`), so it answers on the home network only, over plain HTTP.
Without DNS, test with:

```bash
curl -H 'Host: <app>.lab.apexkube.xyz' http://192.168.2.240/
```

### 5. Build the app

Replace the sample in `src/app/` with your app, and keep the rules in
[Rules the cluster enforces](#rules-the-cluster-enforces). Work on a branch and open a
pull request: pull requests lint and test only, and merging to `main` deploys.

## Switch on optional pieces

Each piece is a Kustomize component listed in `deploy/kustomization.yaml`. To switch one
on, replace `components: []` with a list and uncomment the lines you want, for example:

```yaml
components:
  - components/vault-secret   # secrets from Vault at secret/k8s/<app>/app
  - components/cronjob        # a scheduled job using the same image
```

To switch everything off again, go back to `components: []`. The next push to `main`
applies the change.

| Component | What it adds | Before you switch it on |
|---|---|---|
| `vault-secret` | Copies the keys at `secret/k8s/<app>/app` into the Secret `app-secrets`, loaded as environment variables. Changing a value in Vault restarts the app within 5 minutes. | Put at least one key in Vault (below). |
| `configmap` | Non-secret settings as environment variables (ConfigMap `app-config`). | Edit the values in `deploy/components/configmap/kustomization.yaml`. |
| `cronjob` | A CronJob `app-job` that runs your image on a schedule (weekdays at 4:30 PM Toronto time to start). | Set `schedule` and `command` in `deploy/components/cronjob/cronjob.yaml`. |
| `pvc` | A 1 GiB volume mounted at `/data`. It lives on one node's disk, isn't backed up, and limits the app to one pod. Use it as a cache only. | Nothing. |

Store a secret for the app (the `vault` CLI, logged in to the homelab Vault):

```bash
vault kv put secret/k8s/<app>/app API_KEY=-          # reads the value from stdin
vault kv patch secret/k8s/<app>/app OTHER_KEY=value  # add a key, keep the rest
```

Each key becomes an environment variable with the same name. To use one as a setting,
add a matching field to `Settings` in `src/app/config.py` (for `API_KEY`, `api_key: str = ""`).
Locally, put the same names in `.env`.

## Roll back

If a deploy is broken, the old pods keep serving: the rollout waits for the new pods to
pass `/healthz`, and the run fails after about 3 minutes. To go back, revert the bad
commit and push:

```bash
git revert <commit> && git push
```

For a quick fix, `kubectl -n <app> rollout undo deploy/app` works too, but the next push
redeploys `main`.

## Move a POC from lab to a public domain

**Not possible yet.** Every POC today is published at `<app>.lab.apexkube.xyz` on the
lab Gateway (`192.168.2.240`), over plain HTTP with no login. There's no HTTPS and no
Gateway meant for public apps. This section says what has to be built first, and the
steps that will apply once it is.

> **Warning:** the home router forwards ports 80 and 443 to the lab Gateway. That
> Gateway answers for any hostname, so every lab app can be reached from the internet
> through the home IP address. Switch those forwards off until the public Gateway below
> exists, or point them at it once it does.

### What has to be built first (once, in the platform)

| Piece | Why | Status |
|---|---|---|
| A way in from the internet: ports 80/443 forwarded on the home router (or a Cloudflare Tunnel) | So outside traffic reaches the cluster | Exists, but points at the lab Gateway; move it to the public Gateway |
| A separate public Gateway, used only by apps marked public | The current Gateway answers for any hostname, so opening it up would expose every lab app | Not built |
| cert-manager with Let's Encrypt | Public sites need HTTPS | Not built |
| A public domain choice in onboard-app (`POC_DOMAINS` in platform-admin's `scripts/common.sh`) and in the deploy workflow | onboard-app only offers `lab.apexkube.xyz` today | Not built |
| A DNS record at the registrar for each public name (`www.apexkube.xyz` or `<app>.apexkube.xyz`), pointing at the tunnel or the home IP | So the name reaches the way in | Not built |

### Get the app ready while it's still in lab

These apply now and don't depend on the pieces above:

- Keep every secret in Vault, never in the repo or the image. The repo is public.
- Put a login in front of anything that shouldn't be open to everyone.
- Remove test pages, sample data and debug settings.
- Take out the `noindex` tag if search engines should find the site (poc-web has one).
- Check the app copes with restarts and two pods, or switch on `pvc` knowing it means
  one pod on one node's disk, with no backup.

### Move it (planned steps, once the platform pieces exist)

1. Add the DNS record for the public name at the registrar.
2. Run **onboard-app** again with the public domain or name, so the repo's
   `APP_HOSTNAME` changes and the app's route moves to the public Gateway.
3. Push to `main` or run the pipeline. It redeploys on the public name, and
   cert-manager fetches its HTTPS certificate.
4. Check `https://<name>/` from outside the home network, for example on mobile data.

The exact inputs for step 2 will be written here once that piece is built. Until
then, keep router ports away from `192.168.2.240`: the lab Gateway answers for any
hostname, so forwarding to it opens every lab app to the internet.

## Remove a POC

In `apexkube-devops/platform-admin`, open **Actions → offboard-app → Run workflow**
with app `<app>`, repo `apexkube-devops/<app>`, and the app name typed again in
**confirm**. It deletes the namespace and everything in it (volume included), the Vault
role and policy, and the repo's deploy secrets and variables. It leaves the repo, and
the values in Vault at `secret/k8s/<app>/`. Remove those by hand if you're done with
them:

```bash
vault kv metadata delete secret/k8s/<app>/app
```

## If something goes wrong

| What you see | What to do |
|---|---|
| Runs sit at "Waiting for a runner" | Check that the org's Actions settings allow the new repo. |
| init fails on the repo name | Rename the repo to lowercase letters, digits and `-`, then run init again. |
| pipeline says "Repo not onboarded" | Run onboard-app (step 3). |
| The deploy job is skipped | The repo isn't onboarded yet, or the run was for a pull request. |
| "Manifests must not set namespace" | Remove `namespace:` from files in `deploy/`. |
| Rollout times out | The new pods don't pass `/healthz` on port 8080. See the pod logs: `kubectl -n <app> logs deploy/app`. |
| "exceeded quota" | The namespace allows 2 CPU and 10 pods in total. Lower `replicas` or the pod limits. |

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
