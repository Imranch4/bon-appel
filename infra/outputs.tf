output "adresse" {
  description = "La page en ligne."
  value       = "https://${azurerm_container_app.bon_appel.ingress[0].fqdn}"
}

# Ces trois numéros ne sont pas des mots de passe. GitHub Actions en a besoin pour trouver le compte.
output "variables_github" {
  value = {
    AZURE_CLIENT_ID       = azurerm_user_assigned_identity.github.client_id
    AZURE_TENANT_ID       = azurerm_user_assigned_identity.github.tenant_id
    AZURE_SUBSCRIPTION_ID = split("/", azurerm_resource_group.bon_appel.id)[2]
  }
}
