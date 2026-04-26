terraform {
  required_version = ">= 1.6.0"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

provider "local" {}

resource "local_file" "aegis_stack_summary" {
  filename = "${path.module}/stack-summary.txt"
  content  = "AegisAI stack placeholder: api-python, gateway-node, monitoring"
}
