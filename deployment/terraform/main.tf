terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

variable "project_id" {
  type        = string
  description = "Google Cloud project ID for deploying the synthetic agent."
}

variable "region" {
  type        = string
  default     = "us-central1"
  description = "Deployment region."
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Secure Secret Manager secret (value is injected out-of-band, never hardcoded in Terraform).
resource "google_secret_manager_secret" "agent_api_key" {
  secret_id = "travel-concierge-api-key"
  replication {
    auto {}
  }
}

resource "google_service_account" "agent_runtime_sa" {
  account_id   = "travel-concierge-runtime"
  display_name = "Travel Concierge Agent Runtime Service Account"
}

resource "google_secret_manager_secret_iam_member" "runtime_secret_access" {
  secret_id = google_secret_manager_secret.agent_api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent_runtime_sa.email}"
}
