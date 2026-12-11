output "service_url" {
  description = "Public URL of the web service."
  value       = render_web_service.app.url
}

output "database_id" {
  description = "Id of the Render PostgreSQL instance."
  value       = render_postgres.db.id
}
