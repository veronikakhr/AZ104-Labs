import subprocess
import time

RG_NAME = "az104-rg8"
LOCATION = "swedencentral"
VM_SIZE = "Standard_D2s_v3"
ADMIN_USER = "localadmin"
ADMIN_PASS = "Pa$$w0rd12345678"
VMSS_NAME = "vmss1"
AUTOSCALE_NAME = "vmss1-autoscale"

VM_SIZES_FALLBACK = [
    "Standard_D2s_v3",
    "Standard_D2as_v4",
    "Standard_D2s_v4",
    "Standard_B2ms",
    "Standard_B2s",
    "Standard_F2s_v2",
    "Standard_A2_v2",
]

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
        print(f"Помилка: {result.stderr.strip()}\n")
        return False

def resize_vm(vm_name):
    print(f"Зміна розміру {vm_name}...")
    for size in VM_SIZES_FALLBACK:
        res = subprocess.run(
            f"az vm resize --resource-group {RG_NAME} --name {vm_name} --size {size}",
            shell=True, capture_output=True, text=True
        )
        if res.returncode == 0:
            print(f"Змінено на {size}\n")
            return True
        else:
            print(f"{size} недоступний")
    print(f"Жоден розмір не підійшов\n")
    return False

def main():
    print("\n" + "="*55)
    print("LAB 08 - Manage Virtual Machines")
    print("="*55 + "\n")

    print("TASK 1: Розгортання VM у зонах доступності\n")

    run(
        f"az group create --name {RG_NAME} --location {LOCATION}",
        f"Створення Resource Group {RG_NAME}",
        ignore_exists=True
    )

    run(
        f"az network vnet create --resource-group {RG_NAME} "
        f"--name az104-08-vnet1 --address-prefix 10.80.0.0/16 "
        f"--subnet-name subnet0 --subnet-prefix 10.80.0.0/24",
        "Створення VNet az104-08-vnet1 та subnet0",
        ignore_exists=True
    )

    run(
        f"az vm create --resource-group {RG_NAME} --name az104-vm1 "
        f"--image Win2022Datacenter --vnet-name az104-08-vnet1 --subnet subnet0 "
        f"--admin-username {ADMIN_USER} --admin-password {ADMIN_PASS} "
        f"--size {VM_SIZE} --zone 1 --public-ip-sku Standard "
        f"--os-disk-delete-option Delete --nic-delete-option Delete --no-wait",
        "Створення az104-vm1 у Зоні 1 (фоновий режим)"
    )

    run(
        f"az vm create --resource-group {RG_NAME} --name az104-vm2 "
        f"--image Win2022Datacenter --vnet-name az104-08-vnet1 --subnet subnet0 "
        f"--admin-username {ADMIN_USER} --admin-password {ADMIN_PASS} "
        f"--size {VM_SIZE} --zone 2 --public-ip-sku Standard "
        f"--os-disk-delete-option Delete --nic-delete-option Delete",
        "Створення az104-vm2 у Зоні 2 (очікування...)"
    )

    print("TASK 2: Масштабування compute та storage\n")

    resize_vm("az104-vm1")

    run(
        f"az vm disk attach --resource-group {RG_NAME} --vm-name az104-vm1 "
        f"--name az104-vm1-datadisk1 --new --size-gb 32 --sku Standard_LRS",
        "Приєднання Data Disk 32 GB до az104-vm1",
        ignore_exists=True
    )

    print("Лабораторна робота №8 (Task1-2) виконана успішно!")

if __name__ == "__main__":
    main()
