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

# ─────────────────────────────────────────────
# Дані
# ─────────────────────────────────────────────

data "azurerm_subscription" "primary" {}

data "azuread_domains" "default" {
  only_initial = true
}

data "azuread_client_config" "current" {}

# ─────────────────────────────────────────────
# TASK 1: Management Group
# ─────────────────────────────────────────────

# Створюємо Management Group az104-mg1
resource "azurerm_management_group" "mg1" {
  name         = "az104-mg1"
  display_name = "az104-mg1"
}

# Додаємо підписку до Management Group
resource "azurerm_management_group_subscription_association" "mg1_sub" {
  management_group_id = azurerm_management_group.mg1.id
  subscription_id     = data.azurerm_subscription.primary.id
}

# ─────────────────────────────────────────────
# TASK 2: Assign built-in role (VM Contributor)
# до групи IT Lab Administrators на рівні MG
# ─────────────────────────────────────────────

# Шукаємо існуючу групу "IT Lab Administrators" або створюємо нову
# Якщо група вже існує — використовуй data source нижче
# Якщо потрібно створити — розкоментуй resource нижче

# Варіант A: Група вже існує в Entra ID
data "azuread_group" "helpdesk" {
  display_name     = "IT Lab Administrators"
  security_enabled = true
}

# Варіант B: Створити групу (розкоментуй якщо групи ще немає)
# resource "azuread_group" "helpdesk" {
#   display_name     = "IT Lab Administrators"
#   security_enabled = true
# }

# Призначаємо роль "Virtual Machine Contributor" групі на рівні MG
resource "azurerm_role_assignment" "mg1_vm_contributor" {
  scope                = azurerm_management_group.mg1.id
  role_definition_name = "Virtual Machine Contributor"
  principal_id         = data.azuread_group.helpdesk.object_id

  depends_on = [azurerm_management_group_subscription_association.mg1_sub]
}

# ─────────────────────────────────────────────
# TASK 3: Custom RBAC Role
# Клон "Support Request Contributor" з видаленням
# зайвого дозволу на реєстрацію провайдера
# ─────────────────────────────────────────────

resource "azurerm_role_definition" "custom_support_contributor" {
  name        = "Custom Support Request"
  scope       = "/providers/Microsoft.Management/managementGroups/${azurerm_management_group.mg1.name}"
  description = "A custom contributor role for support requests. Allows creating support requests and reading resource groups."

  permissions {
    actions = [
      # Дозволяє читати resource groups (бачити список підписок)
      "Microsoft.Resources/subscriptions/resourceGroups/read",
      # Дозволяє все для Support (створення запитів)
      "Microsoft.Support/*"
    ]
    # Видаляємо дозвіл реєстрації провайдера (принцип найменших привілеїв)
    not_actions = [
      "Microsoft.Support/register/action"
    ]
  }

  # Роль доступна на рівні MG та підписки
  assignable_scopes = [
    "/providers/Microsoft.Management/managementGroups/${azurerm_management_group.mg1.name}",
    data.azurerm_subscription.primary.id
  ]

  depends_on = [azurerm_management_group.mg1]
}

# ─────────────────────────────────────────────
# Новий Entra ID користувач для перевірки ролі
# ─────────────────────────────────────────────

resource "azuread_user" "az104_user1" {
  user_principal_name = "az104-user1@${data.azuread_domains.default.domains[0].domain_name}"
  display_name        = "az104-user1"
  mail_nickname       = "az104-user1"
  password            = "Pa$$w0rd1234!"
  force_password_change_on_next_sign_in = true
}

# Призначаємо кастомну роль новому користувачу на рівні MG
resource "azurerm_role_assignment" "user1_custom_role" {
  scope              = "/providers/Microsoft.Management/managementGroups/${azurerm_management_group.mg1.name}"
  role_definition_id = azurerm_role_definition.custom_support_contributor.role_definition_resource_id
  principal_id       = azuread_user.az104_user1.object_id

  depends_on = [
    azurerm_role_definition.custom_support_contributor,
    azurerm_management_group_subscription_association.mg1_sub
  ]
}

# ─────────────────────────────────────────────
# Outputs для зручності
# ─────────────────────────────────────────────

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
  value       = azuread_user.az104_user1.user_principal_name
  description = "UPN тестового користувача"
}
