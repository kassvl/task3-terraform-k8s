resource "render_postgres" "db" {
  name    = "wsbpizza-pgdb"
  plan    = "free"
  region  = "frankfurt"
  version = "18"
}

resource "render_web_service" "app" {
  name   = "pizzawsb-app"
  plan   = "free"
  region = "frankfurt"

  runtime_source = {
    image = {
      image_url = var.image_url
      tag       = var.image_tag
    }
  }

  health_check_path = "/health"

  env_vars = {
    PORT = { value = "5000" }

    # Plain libpq URL: the app parses it with psycopg2 parse_dsn, which rejects the postgresql+psycopg2:// SQLAlchemy form.
    DATABASE_URL = { value = render_postgres.db.connection_info.internal_connection_string }

    APP_VERSION = { value = var.app_version }
  }
}
