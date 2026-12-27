# Deployment runbook

## Prerequisites
AWS account and approved region, AWS CLI, Terraform >= 1.6, kubectl, Helm 3, approved IAM permissions, quota review and approved images for custom SRI/IRISSA services.

## Terraform
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars; use a globally unique S3 bucket name.
terraform fmt -recursive
terraform init
terraform validate
terraform plan -out=tfplan
terraform show tfplan
# Apply only after plan review and cloud-owner approval:
terraform apply tfplan
```

The example has no remote backend. Configure an approved remote state backend and locking before team or production use. Do not commit state or tfvars containing secrets.

## Configure cluster access
```bash
aws eks update-kubeconfig --region ap-south-2 --name <cluster-name>
kubectl get nodes
```

## Install charts
```bash
helm dependency update ./helm/observability
helm lint ./helm/observability
helm upgrade --install observability ./helm/observability --namespace observability --create-namespace

helm lint ./helm/sri-irissa
helm upgrade --install sri-irissa ./helm/sri-irissa --namespace sri-system --create-namespace
```

The SRI/IRISSA workloads are disabled by default and use placeholder images. Supply reviewed immutable images and configure authentication, TLS, ingress, storage, scrape targets and alert routing before enabling them.

## Smoke checks
```bash
kubectl get pods -A
kubectl get pvc -A
kubectl get events -A --sort-by=.lastTimestamp
```
Verify Prometheus targets, sample ingestion, Grafana authentication, collector health, log filtering, S3 encryption and audit permissions. Run a controlled restart and restore exercise.

## Teardown
Review dependencies and retention obligations, export required artifacts, then remove releases and destroy infrastructure only with explicit owner approval. Persistent volumes, snapshots and S3 objects may outlive workloads.
