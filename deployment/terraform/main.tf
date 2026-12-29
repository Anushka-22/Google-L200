terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_project_service" "required_apis" {
  for_each = toset([
    "aiplatform.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
  ])
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

# Secure Secret Manager secret (value is injected out-of-band, never hardcoded in Terraform).
resource "google_secret_manager_secret" "agent_api_key" {
  secret_id = "travel-concierge-api-key"
  replication {
    auto {}
  }
  depends_on = [google_project_service.required_apis]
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

resource "google_cloud_run_v2_service" "travel_concierge_service" {
  name     = "travel-concierge-agent"
  location = var.region

  template {
    service_account = google_service_account.agent_runtime_sa.email
    containers {
      image = var.container_image
      env {
        name = "GOOGLE_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.agent_api_key.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  depends_on = [
    google_project_service.required_apis,
    google_secret_manager_secret_iam_member.runtime_secret_access,
  ]
}
