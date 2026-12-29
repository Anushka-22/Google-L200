output "service_account_email" {
  value       = google_service_account.agent_runtime_sa.email
  description = "Runtime service account email."
}

output "cloud_run_service_uri" {
  value       = google_cloud_run_v2_service.travel_concierge_service.uri
  description = "Deployed Cloud Run service URL."
}
