import subprocess
import time


def run(cmd, description):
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
    RG       = "az104-rg9c"
    LOCATION = "swedencentral"
    ENV      = "az104-env"
    APP      = "az104-container-app"
    IMAGE    = "mcr.microsoft.com/k8se/quickstart:latest"

    print("  [Підготовка] Розширення та провайдери...")
    run("az extension add --name containerapp --upgrade", "")
    run("az provider register --namespace Microsoft.App --wait",
        "Реєстрація провайдера Microsoft.App")
    run("az provider register --namespace Microsoft.OperationalInsights --wait",
        "Реєстрація провайдера Microsoft.OperationalInsights")

    print("[Task 1] Створення інфраструктури...")
    run(f"az group create --name {RG} --location {LOCATION}",
        f"Resource Group {RG}")

    run(f"az containerapp env create --name {ENV} "
        f"--resource-group {RG} --location {LOCATION}",
        f"Container Apps Environment '{ENV}'")

    run(f"az containerapp create "
        f"--name {APP} "
        f"--resource-group {RG} "
        f"--environment {ENV} "
        f"--image {IMAGE} "
        f"--target-port 80 "
        f"--ingress external "
        f"--min-replicas 1 "
        f"--max-replicas 3",
        f"Container App '{APP}' (quickstart hello world)")

    print("[Task 2] Перевірка деплою...")
    print("Чекаємо 15 секунд поки застосунок запуститься...")
    time.sleep(15)

    fqdn = run(
        f"az containerapp show --name {APP} --resource-group {RG} "
        f"--query properties.configuration.ingress.fqdn -o tsv",
        "Отримання публічної URL адреси"
    )

    run(
        f"az containerapp show --name {APP} --resource-group {RG} "
        f"--query '{{Name:name, Status:properties.runningStatus, "
        f"Replicas:properties.template.scale.minReplicas}}' -o table",
        "Статус Container App"
    )

    print("=" * 55)
    print(f"  Container App  : {APP}")
    print(f"  Environment    : {ENV}")
    print(f"  Resource Group : {RG}")
    print(f"  Image          : {IMAGE}")
    if fqdn:
        print(f"URL            : https://{fqdn}")
    print("=" * 55)
    print("\nLab 09c виконано!")
    if fqdn:
        print(f"\nВідкрий у браузері: https://{fqdn}")


if __name__ == "__main__":
    main()
