output "cluster_name" { value = module.eks.cluster_name }
output "cluster_endpoint" {
  value     = module.eks.cluster_endpoint
  sensitive = true
}
output "vpc_id" { value = module.vpc.vpc_id }
output "private_subnet_ids" { value = module.vpc.private_subnets }
output "archive_bucket" { value = aws_s3_bucket.archive.bucket }
