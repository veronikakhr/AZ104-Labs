import subprocess
import random
import string
import time


def run_command(command, description):
    print(f"Виконується: {description}...")
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"працює\n")
        return result.stdout.strip()
    else:
        print(f"помилка:\n{result.stderr}\n")
        return None


def wait_for_webapp(rg_name, app_name, timeout=300):
    print(f"Чекаємо поки Web App буде готовий...")
    start = time.time()
    while time.time() - start < timeout:
        result = subprocess.run(
            f"az webapp show --name {app_name} --resource-group {rg_name} "
            f"--query state -o tsv",
            shell=True, capture_output=True, text=True
        )
        if result.returncode == 0 and result.stdout.strip() == "Running":
            print(f"Web App готовий!\n")
            return True
        time.sleep(15)
    print("Timeout — Web App не запустився\n")
    return False


def wait_for_slot(rg_name, app_name, slot_name, timeout=180):
    print(f"Чекаємо поки slot '{slot_name}' буде готовий...")
    start = time.time()
    while time.time() - start < timeout:
        result = subprocess.run(
            f"az webapp show --name {app_name} --resource-group {rg_name} "
            f"--slot {slot_name} --query state -o tsv",
            shell=True, capture_output=True, text=True
        )
        if result.returncode == 0 and result.stdout.strip() == "Running":
            print(f"Slot '{slot_name}' готовий!\n")
            return True
        time.sleep(15)
    print(f"Timeout — slot не запустився\n")
    return False


def main():
    rg_name        = "az104-rg9"
    location       = "swedencentral"
    plan_name      = "az104-09a-plan"
    autoscale_name = "az104-09a-autoscale"
    random_suffix  = ''.join(random.choices(string.digits, k=5))
    app_name       = f"az104-webapp-{random_suffix}"
    slot_name      = "staging"
    repo_url       = "https://github.com/Azure-Samples/php-docs-hello-world"
    branch         = "master"

    print(f"  Web App: {app_name}\n")

    run_command(
        f"az group create --name {rg_name} --location {location}",
        f"Створення групи {rg_name}"
    )
    run_command(
        f"az appservice plan create --name {plan_name} --resource-group {rg_name} "
        f"--location {location} --sku S1 --is-linux",
        "Створення App Service Plan (S1 Standard, Linux)"
    )
    print(f"ім'я сайту: {app_name}")
    run_command(
        f'az webapp create --resource-group {rg_name} --plan {plan_name} '
        f'--name {app_name} --runtime "PHP|8.2"',
        f"Створення Web App ({app_name})"
    )

    if not wait_for_webapp(rg_name, app_name):
        print("Зупинка — Web App не запустився.")
        return

    print(f"основний сайт: https://{app_name}.azurewebsites.net\n")

    run_command(
        f"az webapp deployment slot create --name {app_name} "
        f"--resource-group {rg_name} --slot {slot_name}",
        "Створення слота розгортання 'staging'"
    )

    if not wait_for_slot(rg_name, app_name, slot_name):
        print("Зупинка — slot не запустився.")
        return

    print(f"тестовий сайт: https://{app_name}-{slot_name}.azurewebsites.net\n")

    run_command(
        f"az webapp deployment source config --name {app_name} --resource-group {rg_name} "
        f"--slot {slot_name} --repo-url {repo_url} --branch {branch} --manual-integration",
        "Підключення GitHub репозиторію до staging"
    )
    print("Чекаємо 40 секунд поки деплой завершиться...")
    time.sleep(40)
    print(f"  staging URL: https://{app_name}-{slot_name}.azurewebsites.net\n")

    run_command(
        f"az webapp deployment slot swap --resource-group {rg_name} "
        f"--name {app_name} --slot {slot_name} --target-slot production",
        "Swap staging → production"
    )
    print(f"  production URL: https://{app_name}.azurewebsites.net\n")

    run_command(
        f"az monitor autoscale create --resource-group {rg_name} "
        f"--resource {plan_name} --resource-type Microsoft.Web/serverfarms "
        f"--name {autoscale_name} --min-count 1 --max-count 2 --count 1",
        "Створення профілю автомасштабування"
    )
    run_command(
        f'az monitor autoscale rule create --resource-group {rg_name} '
        f'--autoscale-name {autoscale_name} '
        f'--condition "CpuPercentage > 70 avg 5m" --scale out 1',
        "Додавання правила Scale Out (CPU > 70% за 5 хв)"
    )

    print("=" * 55)
    print(f"  Web App        : {app_name}")
    print(f"  Resource Group : {rg_name}")
    print(f"  Production URL : https://{app_name}.azurewebsites.net")
    print(f"  Staging URL    : https://{app_name}-{slot_name}.azurewebsites.net")
    print("=" * 55)
    print("\nLab 09a виконано!")


if __name__ == "__main__":
    main()