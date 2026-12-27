variable "aws_region" {
  description = "AWS region for the pilot."
  type        = string
  default     = "ap-south-2"
}
variable "environment" {
  type    = string
  default = "pilot"
}
variable "cluster_name" {
  type    = string
  default = "nextgen-sno-sri-pilot"
}
variable "kubernetes_version" {
  description = "Confirm EKS version support in the selected region before deployment."
  type        = string
  default     = "1.31"
}
variable "vpc_cidr" {
  type    = string
  default = "10.60.0.0/16"
}
variable "private_subnet_cidrs" {
  type    = list(string)
  default = ["10.60.0.0/20", "10.60.16.0/20", "10.60.32.0/20"]
}
variable "public_subnet_cidrs" {
  type    = list(string)
  default = ["10.60.128.0/24", "10.60.129.0/24", "10.60.130.0/24"]
}
variable "node_instance_types" {
  description = "Confirm ARM64 compatibility for all workload images and agents."
  type        = list(string)
  default     = ["m7g.xlarge"]
}
variable "desired_nodes" {
  type    = number
  default = 3
}
variable "min_nodes" {
  type    = number
  default = 3
}
variable "max_nodes" {
  type    = number
  default = 6
}
variable "archive_bucket_name" {
  description = "Globally unique S3 bucket name."
  type        = string
}
variable "single_nat_gateway" {
  description = "Pilot cost option only; one NAT creates an egress availability dependency."
  type        = bool
  default     = true
}
