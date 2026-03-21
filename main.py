import subprocess
import time
import json
import os
import random
import string


def run(cmd, description=""):
    if description:
        print(f"{description}...")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        if description:
            print(f"OK\n")
        return result.stdout.strip()
    else:
        if description:
            print(f"Помилка:\n{result.stderr}\n")
        return None


def main():
    RG1          = "az104-rg-region1"
    RG2          = "az104-rg-region2"
    LOCATION1    = "swedencentral"
    LOCATION2    = "westus"
    VM_NAME      = "az104-10-vm0"
    VAULT1       = "az104-rsv-region1"
    VAULT2       = "az104-rsv-region2"
    SUFFIX       = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    STORAGE_NAME = f"az104stor{SUFFIX}"

    print("[Task 1] Розгортання інфраструктури...")
    run(f"az group create --name {RG1} --location {LOCATION1}",
        f"Resource Group {RG1}")

    run(
        f"az vm create --resource-group {RG1} --name {VM_NAME} --location {LOCATION1} "
        f"--image Win2022Datacenter --admin-username localadmin "
        f"--admin-password Pa$$w0rd12345678 --size Standard_D2as_v4 "
        f"--public-ip-address \"\" --no-wait",
        f"VM '{VM_NAME}' (Windows Server 2022, --no-wait)"
    )

    print("[Task 2] Recovery Services Vault...")
    run(
        f"az backup vault create --resource-group {RG1} "
        f"--name {VAULT1} --location {LOCATION1}",
        f"Vault '{VAULT1}' у {LOCATION1}"
    )

    print("[Task 3] Налаштування backup...")
    print("Чекаємо поки VM буде готова...")
    run(
        f"az vm wait --created --resource-group {RG1} --name {VM_NAME}",
        "Очікування готовності VM"
    )

    run(
        f"az backup protection enable-for-vm --resource-group {RG1} "
        f"--vault-name {VAULT1} --vm {VM_NAME} --policy-name DefaultPolicy",
        f"Увімкнення backup для '{VM_NAME}' (DefaultPolicy — Daily)"
    )

    print("Чекаємо 30 секунд поки backup налаштується...")
    time.sleep(30)

    run(
        f"az backup protection backup-now "
        f"--resource-group {RG1} "
        f"--vault-name {VAULT1} "
        f"--container-name {VM_NAME} "
        f"--item-name {VM_NAME} "
        f"--backup-management-type AzureIaasVM "
        f"--retain-until 01-01-2026",
        "Запуск першого backup (on-demand)"
    )

    print("[Task 4] Моніторинг — Storage Account + Diagnostic Settings...")
    run(
        f"az storage account create --resource-group {RG1} "
        f"--name {STORAGE_NAME} --location {LOCATION1} --sku Standard_LRS",
        f"Storage Account '{STORAGE_NAME}'"
    )

    vault_id = run(
        f"az backup vault show --name {VAULT1} --resource-group {RG1} --query id -o tsv",
        "Отримання ID Vault"
    )
    storage_id = run(
        f"az storage account show --name {STORAGE_NAME} --resource-group {RG1} --query id -o tsv",
        "Отримання ID Storage Account"
    )

    if vault_id and storage_id:
        logs = [
            {"category": "AzureBackupReport", "enabled": True},
            {"category": "AzureSiteRecoveryJobs", "enabled": True},
            {"category": "AzureSiteRecoveryEvents", "enabled": True},
        ]
        with open("diag_logs.json", "w") as f:
            json.dump(logs, f)

        run(
            f"az monitor diagnostic-settings create "
            f"--name \"Logs-and-Metrics-to-storage\" "
            f"--resource {vault_id} "
            f"--storage-account {storage_id} "
            f"--logs @diag_logs.json",
            "Diagnostic Settings → Storage Account"
        )
        if os.path.exists("diag_logs.json"):
            os.remove("diag_logs.json")

    print("[Task 5] Site Recovery — другий регіон...")
    run(f"az group create --name {RG2} --location {LOCATION2}",
        f"Resource Group {RG2}")

    run(
        f"az backup vault create --resource-group {RG2} "
        f"--name {VAULT2} --location {LOCATION2}",
        f"Vault '{VAULT2}' у {LOCATION2}"
    )

    print("=" * 55)
    print(f"VM             : {VM_NAME}")
    print(f"RG Region1     : {RG1} ({LOCATION1})")
    print(f"RG Region2     : {RG2} ({LOCATION2})")
    print(f"Vault Region1  : {VAULT1}")
    print(f"Vault Region2  : {VAULT2}")
    print(f"Storage        : {STORAGE_NAME}")
    print("=" * 55)

    print("Lab 10 виконано!")

if __name__ == "__main__":
    main()
