import subprocess
import random
import string
import time


def run(cmd, description):
    print(f"  • {description}...")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"OK\n")
        return result.stdout.strip()
    else:
        print(f"Помилка:\n{result.stderr}\n")
        return None


def main():
    RG             = "az104-rg9b"
    LOCATION       = "swedencentral"
    CONTAINER_NAME = "az104-c1"
    IMAGE          = "mcr.microsoft.com/azuredocs/aci-helloworld:latest"
    SUFFIX         = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    DNS_LABEL      = f"az104-c1-{SUFFIX}"

    run(f"az group create --name {RG} --location {LOCATION}",
        f"Resource Group {RG}")

    run(
        f"az container create "
        f"--resource-group {RG} "
        f"--name {CONTAINER_NAME} "
        f"--image {IMAGE} "
        f"--dns-name-label {DNS_LABEL} "
        f"--ports 80 "
        f"--os-type Linux "
        f"--cpu 1 "
        f"--memory 1.5 "
        f"--restart-policy OnFailure",
        f"Розгортання контейнера '{CONTAINER_NAME}' (aci-helloworld)"
    )

    print("Чекаємо 20 секунд поки контейнер запуститься...")
    time.sleep(20)

    fqdn = run(
        f"az container show --resource-group {RG} --name {CONTAINER_NAME} "
        f"--query ipAddress.fqdn -o tsv",
        "Отримання публічної адреси (FQDN)"
    )

    run(
        f"az container logs --resource-group {RG} --name {CONTAINER_NAME}",
        "Перегляд логів контейнера"
    )

    run(
        f"az container show --resource-group {RG} --name {CONTAINER_NAME} "
        f"--query '{{Status:instanceView.state, IP:ipAddress.ip, FQDN:ipAddress.fqdn}}' -o table",
        "Статус контейнера"
    )

    print("=" * 55)
    print(f"  Container      : {CONTAINER_NAME}")
    print(f"  Resource Group : {RG}")
    print(f"  Image          : {IMAGE}")
    print(f"  DNS Label      : {DNS_LABEL}")
    if fqdn:
        print(f"  URL            : http://{fqdn}")
    print("=" * 55)
    print("\nLab 09b виконано!")


if __name__ == "__main__":
    main()
