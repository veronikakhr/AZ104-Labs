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

data "azuread_client_config" "current" {}

resource "azurerm_management_group" "mg1" {
  name         = "az104-mg1"
  display_name = "az104-mg1"
}

resource "azurerm_management_group_subscription_association" "mg1_sub" {
  management_group_id = azurerm_management_group.mg1.id
  subscription_id     = data.azurerm_subscription.primary.id
}

data "azuread_group" "helpdesk" {
  display_name     = "IT Cloud Administrators"
  security_enabled = true
}

resource "azurerm_role_assignment" "mg1_vm_contributor" {
  scope                = azurerm_management_group.mg1.id
  role_definition_name = "Virtual Machine Contributor"
  principal_id         = data.azuread_group.helpdesk.object_id

  depends_on = [azurerm_management_group_subscription_association.mg1_sub]
}

resource "azurerm_role_definition" "custom_support_contributor" {
  name        = "Custom Support Request"
  scope       = "/providers/Microsoft.Management/managementGroups/${azurerm_management_group.mg1.name}"
  description = "Custom role for support requests. Allows creating support requests and reading resource groups."

  permissions {
    actions = [
      "Microsoft.Resources/subscriptions/resourceGroups/read",
      "Microsoft.Support/*"
    ]
    not_actions = [
      "Microsoft.Support/register/action"
    ]
  }

  assignable_scopes = [
    "/providers/Microsoft.Management/managementGroups/${azurerm_management_group.mg1.name}",
    data.azurerm_subscription.primary.id
  ]

  depends_on = [azurerm_management_group.mg1]
}

data "azuread_user" "az104_user1" {
  user_principal_name = "az104-user1@${data.azuread_domains.default.domains[0].domain_name}"
}

resource "azurerm_role_assignment" "user1_custom_role" {
  scope              = "/providers/Microsoft.Management/managementGroups/${azurerm_management_group.mg1.name}"
  role_definition_id = azurerm_role_definition.custom_support_contributor.role_definition_resource_id
  principal_id       = data.azuread_user.az104_user1.object_id

  depends_on = [
    azurerm_role_definition.custom_support_contributor,
    azurerm_management_group_subscription_association.mg1_sub
  ]
}

output "management_group_id" {
  value       = azurerm_management_group.mg1.id
  description = "ID Management Group az104-mg1"
}

output "subscription_id" {
  value       = data.azurerm_subscription.primary.id
  description = "ID поточної підписки"
}

output "custom_role_id" {
  value       = azurerm_role_definition.custom_support_contributor.role_definition_resource_id
  description = "ID кастомної ролі"
}

output "user1_upn" {
  value       = data.azuread_user.az104_user1.user_principal_name
  description = "UPN тестового користувача"
}
