terraform {
  required_providers {
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 2.47.0"
    }
  }
}

provider "azuread" {}

data "azuread_domains" "default" {
  only_initial = true
}

# Створюємо користувача з Job Title та Department (Task 1)
resource "azuread_user" "user1" {
  user_principal_name = "az104-user1@${data.azuread_domains.default.domains[0].domain_name}"
  display_name        = "az104-user1"
  mail_nickname       = "az104-user1"
  password            = "Pa55w.rd1234!" # Зробив пароль трохи складнішим
  
  job_title  = "Cloud Administrator"
  department = "IT"
  usage_location = "UA" # Корисно для призначення ліцензій у майбутньому
}

# Створюємо групу (Task 2)
resource "azuread_group" "group1" {
  display_name     = "IT Cloud Administrators" # Назва з лаби
  security_enabled = true
  mail_nickname    = "itcloudadmins"
}

# Додаємо користувача в групу (Task 3)
resource "azuread_group_member" "example" {
  group_object_id  = azuread_group.group1.object_id
  member_object_id = azuread_user.user1.object_id
}