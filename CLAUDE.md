# Working in this repo

POC app made from `apexkube-devops/poc-template`. Deployed by
`apexkube-devops/poc-platform` workflows to the homelab cluster.

## Rules

- Python 3.13. Don't add another language for app code without asking.
- All code runs in `.venv/` (`make install`). Never install into the system Python or
  with `--user`.
- Runtime dependencies: add to `[project.dependencies]` in `pyproject.toml`, then run
  `make lock` to re-pin `requirements.txt`. Dev tools go in the `dev` extra.
- `make test` (ruff, mypy strict, pytest) must pass before a push.
- Keep `/healthz` cheap and dependency-free; probes call it every few seconds.
- Kubernetes manifests live in `deploy/`. Keep resource names `app`, the image name
  `app-image`, and never add `namespace:`.
- Never commit secrets or `.env`. Secrets go in Vault at `secret/k8s/<app>/app`.
- Ask before deleting or rewriting existing files; present a plan before larger changes.
