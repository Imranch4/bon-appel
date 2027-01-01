terraform {
  required_version = "~> 1.17"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }
  # Le fichier d'état reste sur le PC. Git l'ignore, car il peut contenir des secrets.
}

provider "azurerm" {
  features {}
  # Le numéro d'abonnement vient de la variable ARM_SUBSCRIPTION_ID.
  resource_provider_registrations = "none"
  resource_providers_to_register  = ["Microsoft.App", "Microsoft.ManagedIdentity"]
}
