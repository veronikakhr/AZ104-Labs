import subprocess
import time


def run(cmd, description=""):
    if description:
        print(f"  • {description}...")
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
    RG         = "az104-rg11"
    LOCATION   = "swedencentral"
    VM_NAME    = "az104-11-vm0"
    AG_NAME    = "az104-ops-action-group"
    ALERT_NAME = "az104-vm-delete-alert"
    RULE_NAME  = "az104-maintenance-rule"
    EMAIL      = "veronikakhrabatyn@gmail.com"

    print("[Task 1] Розгортання інфраструктури...")
    run(f"az group create --name {RG} --location {LOCATION}",
        f"Resource Group {RG}")

    run(
        f"az vm create --resource-group {RG} --name {VM_NAME} --location {LOCATION} "
        f"--image Ubuntu2204 --admin-username azureuser --generate-ssh-keys "
        f"--public-ip-address \"\" --size Standard_D2as_v4",
        f"VM '{VM_NAME}' (Ubuntu 22.04, Standard_D2as_v4)"
    )

    vm_id = run(
        f"az vm show --resource-group {RG} --name {VM_NAME} --query id -o tsv",
        "Отримання ID віртуальної машини"
    )
    if not vm_id:
        print("VM не знайдено. Зупинка.")
        return

    print("[Task 2-3] Створення Action Group та Alert Rule...")
    run(
        f"az monitor action-group create "
        f"--resource-group {RG} "
        f"--name {AG_NAME} "
        f"--short-name OpsAG "
        f"--action email NotifyAdmin {EMAIL}",
        f"Action Group '{AG_NAME}' → {EMAIL}"
    )

    ag_id = run(
        f"az monitor action-group show --resource-group {RG} "
        f"--name {AG_NAME} --query id -o tsv",
        "Отримання ID Action Group"
    )
    if not ag_id:
        print("Action Group не знайдено. Зупинка.")
        return

    run(
        f"az monitor activity-log alert create "
        f"--resource-group {RG} "
        f"--name {ALERT_NAME} "
        f"--scope {vm_id} "
        f"--condition \"category=Administrative and operationName=Microsoft.Compute/virtualMachines/delete\" "
        f"--action-group {ag_id} "
        f"--description \"Alert when VM is deleted\"",
        f"Alert Rule '{ALERT_NAME}'"
    )

    print("Чекаємо 30 секунд поки alert rule задеплоїться...")
    time.sleep(30)

    print("[Task 4] Тригер алерту — видалення VM...")
    run(
        f"az vm delete --resource-group {RG} --name {VM_NAME} --yes --no-wait",
        f"Видалення '{VM_NAME}'"
    )

    print("[Task 5] Alert Processing Rule...")
    rg_id = run(
        f"az group show --name {RG} --query id -o tsv",
        "Отримання ID Resource Group"
    )
    if rg_id:
        run(
            f"az monitor alert-processing-rule create "
            f"--name {RULE_NAME} "
            f"--resource-group {RG} "
            f"--scopes {rg_id} "
            f"--rule-type RemoveAllActionGroups "
            f"--description \"Suppress alerts during planned maintenance\" "
            f"--enabled true",
            f"Alert Processing Rule '{RULE_NAME}'"
        )

    print("[Task 6] Перегляд Activity Log...")
    time.sleep(15)
    logs = run(
        f"az monitor activity-log list "
        f"--resource-group {RG} --max-events 10 "
        f"--query \"[].{{Time:eventTimestamp, Operation:operationName.localizedValue, Status:status.localizedValue}}\" "
        f"--output table"
    )
    if logs:
        print("Activity Log (останні 10 подій):")
        print("" + "-" * 70)
        for line in logs.split("\n"):
            print(f"  {line}")
        print("  " + "-" * 70 + "\n")

    print("=" * 55)
    print(f"Resource Group : {RG}")
    print(f"VM             : {VM_NAME} (видалена)")
    print(f"Alert Rule     : {ALERT_NAME}")
    print(f"Action Group   : {AG_NAME} → {EMAIL}")
    print(f"Processing Rule: {RULE_NAME}")
    print("=" * 55)
    print("Lab 11 виконано!")


if __name__ == "__main__":
    main()
