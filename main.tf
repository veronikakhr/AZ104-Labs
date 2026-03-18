terraform {
  required_providers {
    azurerm = { 
      source  = "hashicorp/azurerm"
      version = "~> 3.0" 
    }
    azuread = { 
      source  = "hashicorp/azuread"
      version = "~> 2.0" 
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id = "138d1de6-83b0-4009-91e0-66fc8dd96982"
}

provider "azuread" {}

data "azurerm_subscription" "primary" {}

data "azuread_domains" "default" {
  only_initial = true
}

# Пошук користувача az104-user1 
data "azuread_user" "user1" {
  user_principal_name = "az104-user1@${data.azuread_domains.default.domains[0].domain_name}"
}

# Task 1: Перша група ресурсів
resource "azurerm_resource_group" "rg1" {
  name     = "az104-02a-rg1"
  location = "East US"
}

# Task 1: Друга група ресурсів
resource "azurerm_resource_group" "rg2" {
  name     = "az104-02a-rg2"
  location = "East US"
}

# Task 2: Призначення ролі "Reader" на рівні ПІДПИСКИ
# Це автоматично дасть доступ до обох RG (наслідування)
resource "azurerm_role_assignment" "az104_reader" {
  scope                = data.azurerm_subscription.primary.id
  role_definition_name = "Reader"
  principal_id         = data.azuread_user.user1.object_id
}