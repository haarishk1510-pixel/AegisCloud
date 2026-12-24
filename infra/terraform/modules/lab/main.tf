terraform {
  required_providers {
    kubernetes = {
      source = "hashicorp/kubernetes"
    }
  }
}

variable "cluster" {
  type = string
}

resource "kubernetes_namespace_v1" "space" {
  for_each = toset(["aegis-lab", "aegis-monitoring"])
  metadata {
    name = each.key
    labels = {
      "aegis.local/cluster" = var.cluster
    }
  }
  lifecycle {
    prevent_destroy = true
  }
}

locals {
  lab = kubernetes_namespace_v1.space["aegis-lab"].metadata[0].name
}

resource "kubernetes_network_policy_v1" "deny" {
  metadata {
    name      = "lab-default-deny"
    namespace = local.lab
  }
  spec {
    pod_selector {}
    policy_types = ["Ingress", "Egress"]
  }
  lifecycle {
    prevent_destroy = true
  }
}

resource "kubernetes_network_policy_v1" "demo" {
  metadata {
    name      = "demo-http-dns"
    namespace = local.lab
  }
  spec {
    pod_selector {
      match_labels = { app = "demo" }
    }
    policy_types = ["Ingress", "Egress"]
    ingress {
      from {
        pod_selector {
          match_labels = { app = "demo" }
        }
      }
      ports {
        port     = "8080"
        protocol = "TCP"
      }
    }
    egress {
      to {
        pod_selector {
          match_labels = { app = "demo" }
        }
      }
      ports {
        port     = "8080"
        protocol = "TCP"
      }
    }
    egress {
      to {
        namespace_selector {
          match_labels = { "kubernetes.io/metadata.name" = "kube-system" }
        }
        pod_selector {
          match_labels = { "k8s-app" = "kube-dns" }
        }
      }
      dynamic "ports" {
        for_each = ["UDP", "TCP"]
        content {
          port     = "53"
          protocol = ports.value
        }
      }
    }
  }
  lifecycle {
    prevent_destroy = true
  }
}
