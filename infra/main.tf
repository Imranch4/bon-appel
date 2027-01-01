# Tout est dans un seul groupe : le supprimer supprime tout.
resource "azurerm_resource_group" "bon_appel" {
  name     = "bon-appel"
  location = var.region
}

# ---------- L'application ----------
resource "azurerm_container_app_environment" "bon_appel" {
  name                = "bon-appel"
  resource_group_name = azurerm_resource_group.bon_appel.name
  location            = azurerm_resource_group.bon_appel.location
  # Pas de stockage des journaux : il serait payant. On peut les lire en direct.
}

resource "azurerm_container_app" "bon_appel" {
  name                         = "bon-appel"
  resource_group_name          = azurerm_resource_group.bon_appel.name
  container_app_environment_id = azurerm_container_app_environment.bon_appel.id
  revision_mode                = "Single"

  ingress {
    external_enabled = true
    target_port      = 8501 # la page ; le service, lui, n'est pas joignable d'Internet
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 0 # s'arrête quand personne ne vient
    max_replicas = 1 # le coût ne peut pas se multiplier

    container {
      name   = "page"
      image  = var.image
      cpu    = 0.25
      memory = "0.5Gi"
      env {
        name  = "ADRESSE_SERVICE"
        value = "http://127.0.0.1:8000"
      }
      startup_probe {
        transport               = "HTTP"
        port                    = 8501
        path                    = "/_stcore/health"
        interval_seconds        = 5
        failure_count_threshold = 24
      }
    }

    container {
      name    = "service"
      image   = var.image
      cpu     = 0.25
      memory  = "0.5Gi"
      command = ["python", "-m", "uvicorn", "service:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
      startup_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/sante"
        interval_seconds        = 5
        failure_count_threshold = 24
      }
    }
  }

  lifecycle {
    # GitHub Actions change l'image à chaque version : Terraform ne doit pas remettre l'ancienne.
    ignore_changes = [template[0].container[0].image, template[0].container[1].image]
  }
}

# ---------- La mise en ligne depuis GitHub, sans mot de passe ----------
# GitHub prouve à Azure qu'il agit pour la branche main de ce dépôt. Aucune clé n'est à garder.
resource "azurerm_user_assigned_identity" "github" {
  name                = "bon-appel-github"
  resource_group_name = azurerm_resource_group.bon_appel.name
  location            = azurerm_resource_group.bon_appel.location
}

resource "azurerm_federated_identity_credential" "main" {
  name                      = "branche-main"
  user_assigned_identity_id = azurerm_user_assigned_identity.github.id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = "https://token.actions.githubusercontent.com"
  subject                   = "${var.depot_github}:ref:refs/heads/main"
}

resource "azurerm_role_assignment" "github" {
  scope                = azurerm_container_app.bon_appel.id # cette application, et rien d'autre
  role_definition_name = "Contributor"
  principal_id         = azurerm_user_assigned_identity.github.principal_id
}
