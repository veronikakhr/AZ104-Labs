import subprocess

RG_NAME = "az104-rg8"
LOCATION = "swedencentral"
ADMIN_USER = "localadmin"
ADMIN_PASS = "Pa$$w0rd12345678"
VMSS_NAME = "vmss1"
AUTOSCALE_NAME = "vmss1-autoscale"
VMSS_SIZE = "Standard_D2s_v3"  

def run(command, description, ignore_exists=False):
    print(f"{description}...")
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"Готово\n")
        return True
    elif ignore_exists and ("already exists" in result.stderr or "already attached" in result.stderr):
        print(f"Вже існує\n")
        return True
    else:
        print(f"Помилка: {result.stderr.strip()[:300]}\n")
        return False

def main():
    print("\n" + "="*55)
    print("LAB 08 — Task 3 & 4")
    print("="*55 + "\n")

    print("TASK 3: Створення VM Scale Set\n")

    run(
        f"az network vnet create --resource-group {RG_NAME} "
        f"--name vmss-vnet --address-prefix 10.82.0.0/20 "
        f"--subnet-name subnet0 --subnet-prefix 10.82.0.0/24",
        "Створення VNet vmss-vnet",
        ignore_exists=True
    )

    run(
        f"az network nsg create --resource-group {RG_NAME} --name vmss1-nsg",
        "Створення NSG vmss1-nsg",
        ignore_exists=True
    )

    run(
        f"az network nsg rule create --resource-group {RG_NAME} --nsg-name vmss1-nsg "
        f"--name allow-http --priority 1010 --protocol Tcp "
        f"--destination-port-ranges 80 --access Allow",
        "Правило allow-http в NSG",
        ignore_exists=True
    )

    print(f"Використовуємо розмір: {VMSS_SIZE} (2 cores x 2 instances = 4 cores)\n")

    vmss_ok = run(
        f"az vmss create --resource-group {RG_NAME} --name {VMSS_NAME} "
        f"--image Win2022Datacenter --vm-sku {VMSS_SIZE} "
        f"--instance-count 2 --admin-username {ADMIN_USER} --admin-password {ADMIN_PASS} "
        f"--zones 1 2 3 --orchestration-mode Uniform "
        f"--disable-overprovision --upgrade-policy-mode Automatic "
        f"--vnet-name vmss-vnet --subnet subnet0 --nsg vmss1-nsg",
        f"Розгортання VMSS {VMSS_NAME} у зонах 1 2 3"
    )

    if not vmss_ok:
        print("VMSS не створено — Task 4 пропускається.")
        return

    print("TASK 4: Налаштування автомасштабування\n")

    autoscale_ok = run(
        f"az monitor autoscale create --resource-group {RG_NAME} "
        f"--resource {VMSS_NAME} "
        f"--resource-type Microsoft.Compute/virtualMachineScaleSets "
        f"--name {AUTOSCALE_NAME} --min-count 1 --max-count 5 --count 2",
        "Створення профілю автомасштабування"
    )

    if not autoscale_ok:
        print("Autoscale не створено.")
        return

    run(
        f"az monitor autoscale rule create --resource-group {RG_NAME} "
        f"--autoscale-name {AUTOSCALE_NAME} "
        f"--condition \"Percentage CPU > 75 avg 5m\" --scale out 1",
        "Правило Scale Out (CPU > 75%)"
    )

    run(
        f"az monitor autoscale rule create --resource-group {RG_NAME} "
        f"--autoscale-name {AUTOSCALE_NAME} "
        f"--condition \"Percentage CPU < 25 avg 5m\" --scale in 1",
        "Правило Scale In (CPU < 25%)"
    )

    print("="*55)
    print("Task 3 і Task 4 виконані успішно!")
    print("="*55)

if __name__ == "__main__":
    main()
