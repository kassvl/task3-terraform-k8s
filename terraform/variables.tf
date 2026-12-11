variable "render_api_key" {
  description = "Render API key (Account Settings > API Keys)."
  type        = string
  sensitive   = true
}

variable "render_owner_id" {
  description = "Render owner (workspace) id, e.g. tea-xxxxxxxx or usr-xxxxxxxx."
  type        = string
}

variable "image_url" {
  description = "Container image repository on GHCR, without a tag."
  type        = string
  default     = "ghcr.io/kassvl/task2-render"
}

variable "image_tag" {
  description = "Image tag to deploy."
  type        = string
  default     = "latest"
}

variable "app_version" {
  description = "Value of the APP_VERSION env var. Changing it is a pure in-place update of the web service."
  type        = string
  default     = "v1"
}
