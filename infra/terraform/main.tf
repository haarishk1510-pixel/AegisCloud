terraform {
  required_version = ">= 1.9, < 2.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.0"
    }
  }
}

variable "cluster" {
  description = "Dedicated Kind cluster. Use a separate state directory per cluster."
  type        = string
  default     = "aegis"
  validation {
    condition     = contains(["aegis", "aegis-ci"], var.cluster)
    error_message = "Only the local lab and disposable CI cluster are supported."
  }
}

provider "kubernetes" {
  config_path    = abspath("${path.root}/../../.local/${var.cluster == "aegis" ? "kubeconfig" : "ci-kubeconfig"}")
  config_context = "kind-${var.cluster}"
}

module "lab" {
  source  = "./modules/lab"
  cluster = var.cluster
}
