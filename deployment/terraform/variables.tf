variable "project_id" {
  type        = string
  description = "Google Cloud project ID for deploying the synthetic agent."
}

variable "region" {
  type        = string
  default     = "us-central1"
  description = "Deployment region."
}

variable "container_image" {
  type        = string
  default     = "us-central1-docker.pkg.dev/example-project/agents/travel-concierge:latest"
  description = "Container image URI for the Cloud Run agent service."
}
