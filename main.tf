terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id = "138d1de6-83b0-4009-91e0-66fc8dd96982"
}

# Task 1: Resource Group з тегом
resource "azurerm_resource_group" "rg2" {
  name     = "az104-rg2"
  location = "East US"
  tags = {
    "Cost Center" = "000"
  }
}

# Task 3: Policy — успадкування тегу
data "azurerm_policy_definition" "inherit_tag" {
  display_name = "Inherit a tag from the resource group if missing"
}

resource "azurerm_resource_group_policy_assignment" "inherit_cost_center" {
  name                 = "inherit-cost-center-tag"
  resource_group_id    = azurerm_resource_group.rg2.id
  policy_definition_id = data.azurerm_policy_definition.inherit_tag.id
  display_name         = "Inherit the Cost Center tag and its value 000 from the resource group if missing"
  description          = "Inherit the Cost Center tag and its value 000 from the resource group if missing"
  location             = "eastus"

  identity {
    type = "SystemAssigned"
  }

  parameters = jsonencode({
    tagName = { value = "Cost Center" }
  })
}

resource "azurerm_resource_group_policy_remediation" "remediate_cost_center" {
  name                 = "remediate-cost-center"
  resource_group_id    = azurerm_resource_group.rg2.id
  policy_assignment_id = azurerm_resource_group_policy_assignment.inherit_cost_center.id
  policy_definition_id = data.azurerm_policy_definition.inherit_tag.id
}

# Task 4: Resource Lock
resource "azurerm_management_lock" "rg_lock" {
  name       = "rg-lock"
  scope      = azurerm_resource_group.rg2.id
  lock_level = "CanNotDelete"
  notes      = "Locked to prevent accidental deletion"
}
