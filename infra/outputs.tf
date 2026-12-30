output "service_url" {
  value = google_cloud_run_v2_service.agent.uri
}

output "image_prefix" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.agents.repository_id}"
}