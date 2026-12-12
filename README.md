# task3-terraform-k8s

Flask + PostgreSQL task list, deployed two ways: with Terraform on Render, and on a multi-node Kubernetes cluster.

| Path | Contents |
| --- | --- |
| `app.py`, `templates/`, `schema.sql`, `Dockerfile` | The application. It reads `DATABASE_URL` (or `DB_*` variables), listens on `PORT`, shows the serving container's hostname, and exposes `/health`. |
| `terraform/` | Render provider, `render_postgres` and `render_web_service`. |
| `k8s/` | Manifests (`00-`, `10-`, `20-`), `kind-config.yaml`, and `EXPERIMENTS.md`. |

The image is `ghcr.io/kassvl/task3-terraform-k8s:latest`, built by the `image` GitHub Actions workflow of this repository. To build it locally: `docker build -t ghcr.io/kassvl/task3-terraform-k8s:latest .`

## Part 1: Terraform on Render

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in render_api_key and render_owner_id; the file is git-ignored
terraform init
terraform validate
terraform plan
terraform apply
terraform output
```

Resources: Postgres `wsbpizza-pgdb` (free, frankfurt, version 18) and web service `pizzawsb-app` (free, frankfurt) running the GHCR image.
`DATABASE_URL` is the database's plain internal connection string. A `postgresql+psycopg2://` prefix (for SQLAlchemy) must not be added:
the app uses `psycopg2.extensions.parse_dsn`, which rejects it.

Image repository and tag are variables (`image_url`, `image_tag`).

In-place update demo: after the first apply, rename the database in `main.tf` (`wsbpizza-pgdb` to
`wsbpizza-pgdb2`). The plan reads `Plan: 0 to add, 1 to change, 0 to destroy.` and only the database changes.
Changing the web service instead (for example `app_version`) fails on the free plan: Render rejects web service
updates there with "maintenance mode can only be configured for non-free tier services". Finish with `terraform destroy` to remove both resources.

Never commit `terraform.tfvars` or state files; `terraform/.gitignore` excludes them.

## Part 2: Kubernetes

Needs a multi-node cluster: Killercoda's two-node playground, or local kind:

```bash
kind create cluster --name pizzawsb --config k8s/kind-config.yaml
kubectl apply -f k8s/00-namespace.yaml -f k8s/10-postgres.yaml -f k8s/20-app.yaml
curl http://localhost:30080/health
```

Do not run `kubectl apply -f k8s/`: the directory also holds the kind config, which is not a Kubernetes object.
The Secret holds demo credentials only. Postgres stores data in an `emptyDir`, so it is ephemeral.
The step-by-step self-healing, scaling and rolling-update experiments with screenshot hints are in `k8s/EXPERIMENTS.md`.
