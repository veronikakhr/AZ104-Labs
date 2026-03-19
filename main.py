from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.resource import ResourceManagementClient

SUBSCRIPTION_ID = "138d1de6-83b0-4009-91e0-66fc8dd96982"
RESOURCE_GROUP = "az104-rg5"
LOCATION = "eastus2"

VM_SIZES = [
    "Standard_D2s_v3",
    "Standard_B2s",
    "Standard_F2s_v2",
    "Standard_D2_v3",
    "Standard_A2_v2",
    "Standard_DS2_v2",
]

credential = DefaultAzureCredential()
compute_client = ComputeManagementClient(credential, SUBSCRIPTION_ID)
network_client = NetworkManagementClient(credential, SUBSCRIPTION_ID)
resource_client = ResourceManagementClient(credential, SUBSCRIPTION_ID)


def find_available_size():
    """Знаходить перший доступний розмір VM"""
    print("Перевіряємо доступні розміри VM в", LOCATION)
    available = compute_client.virtual_machine_sizes.list(LOCATION)
    available_names = {s.name for s in available}
    
    for size in VM_SIZES:
        if size in available_names:
            try:
                usage = compute_client.usage.list(LOCATION)
                print(f"  Перевіряємо {size}...")
                return size
            except Exception:
                continue
    return VM_SIZES[0]


def create_vnet(name, address_space, subnet_name, subnet_prefix):
    print(f"Створюємо VNet: {name}")
    poller = network_client.virtual_networks.begin_create_or_update(
        RESOURCE_GROUP, name,
        {
            "location": LOCATION,
            "address_space": {"address_prefixes": [address_space]},
            "subnets": [{"name": subnet_name, "address_prefix": subnet_prefix}]
        }
    )
    result = poller.result()
    print(f"VNet {name} створено")
    return result


def create_nic(nic_name, subnet_id):
    print(f"Створюємо NIC: {nic_name}")
    poller = network_client.network_interfaces.begin_create_or_update(
        RESOURCE_GROUP, nic_name,
        {
            "location": LOCATION,
            "ip_configurations": [{
                "name": "ipconfig1",
                "subnet": {"id": subnet_id},
                "private_ip_allocation_method": "Dynamic"
            }]
        }
    )
    result = poller.result()
    print(f"NIC {nic_name} створено, IP: {result.ip_configurations[0].private_ip_address}")
    return result


def create_vm(vm_name, nic_id, vm_size):
    print(f"Створюємо VM: {vm_name} (розмір: {vm_size})")
    
    for size in [vm_size] + VM_SIZES:
        try:
            poller = compute_client.virtual_machines.begin_create_or_update(
                RESOURCE_GROUP, vm_name,
                {
                    "location": LOCATION,
                    "hardware_profile": {"vm_size": size},
                    "storage_profile": {
                        "image_reference": {
                            "publisher": "MicrosoftWindowsServer",
                            "offer": "WindowsServer",
                            "sku": "2022-Datacenter",
                            "version": "latest"
                        },
                        "os_disk": {
                            "caching": "ReadWrite",
                            "managed_disk": {"storage_account_type": "Standard_LRS"},
                            "create_option": "FromImage"
                        }
                    },
                    "os_profile": {
                        "computer_name": vm_name[:15],
                        "admin_username": "localadmin",
                        "admin_password": "Pa$$w0rd1234!"
                    },
                    "network_profile": {
                        "network_interfaces": [{"id": nic_id}]
                    },
                    "diagnostics_profile": {
                        "boot_diagnostics": {"enabled": False}
                    }
                }
            )
            result = poller.result()
            print(f"VM {vm_name} створено з розміром {size}")
            return result
        except Exception as e:
            if "SkuNotAvailable" in str(e) or "Capacity" in str(e):
                print(f"  ⚠️  {size} недоступний, пробуємо наступний...")
                continue
            else:
                raise e
    
    raise Exception(f"Жоден розмір VM не доступний в {LOCATION}")


def create_peering(vnet1_name, vnet2_name, vnet2_id):
    print(f"Створюємо peering: {vnet1_name} -> {vnet2_name}")
    poller = network_client.virtual_network_peerings.begin_create_or_update(
        RESOURCE_GROUP, vnet1_name,
        f"{vnet1_name}-to-{vnet2_name}",
        {
            "allow_virtual_network_access": True,
            "allow_forwarded_traffic": True,
            "remote_virtual_network": {"id": vnet2_id}
        }
    )
    poller.result()
    print(f"Peering {vnet1_name} -> {vnet2_name} створено")


def create_route_table():
    print("Створюємо Route Table: rt-CoreServices")
    
    poller = network_client.subnets.begin_create_or_update(
        RESOURCE_GROUP, "CoreServicesVnet", "perimeter",
        {"address_prefix": "10.0.1.0/24"}
    )
    subnet = poller.result()
    print("Subnet perimeter створено")
    
    poller = network_client.route_tables.begin_create_or_update(
        RESOURCE_GROUP, "rt-CoreServices",
        {
            "location": LOCATION,
            "disable_bgp_route_propagation": True,
            "routes": [{
                "name": "PerimetertoCore",
                "address_prefix": "10.0.0.0/16",
                "next_hop_type": "VirtualAppliance",
                "next_hop_ip_address": "10.0.1.7"
            }]
        }
    )
    rt = poller.result()
    print("Route Table rt-CoreServices створено")
    
    core_subnet = network_client.subnets.get(
        RESOURCE_GROUP, "CoreServicesVnet", "Core"
    )
    core_subnet.route_table = {"id": rt.id}
    poller = network_client.subnets.begin_create_or_update(
        RESOURCE_GROUP, "CoreServicesVnet", "Core",
        core_subnet
    )
    poller.result()
    print("Route Table прив'язано до Core subnet")


def main():
    print("=" * 50)
    print("LAB 05 - Implement Intersite Connectivity")
    print("=" * 50)

    core_vnet = create_vnet(
        "CoreServicesVnet", "10.0.0.0/16", "Core", "10.0.0.0/24"
    )
    core_subnet_id = core_vnet.subnets[0].id
    core_nic = create_nic("CoreServicesVM-nic", core_subnet_id)
    create_vm("CoreServicesVM", core_nic.id, "Standard_D2s_v3")

    mfg_vnet = create_vnet(
        "ManufacturingVnet", "172.16.0.0/16", "Manufacturing", "172.16.0.0/24"
    )
    mfg_subnet_id = mfg_vnet.subnets[0].id
    mfg_nic = create_nic("ManufacturingVM-nic", mfg_subnet_id)
    create_vm("ManufacturingVM", mfg_nic.id, "Standard_D2s_v3")

    create_peering("CoreServicesVnet", "ManufacturingVnet", mfg_vnet.id)
    create_peering("ManufacturingVnet", "CoreServicesVnet", core_vnet.id)

    create_route_table()

    print("\n" + "=" * 50)
    print("Лабораторна робота виконана успішно!")
    
    core_nic_updated = network_client.network_interfaces.get(
        RESOURCE_GROUP, "CoreServicesVM-nic"
    )
    mfg_nic_updated = network_client.network_interfaces.get(
        RESOURCE_GROUP, "ManufacturingVM-nic"
    )
    print(f"CoreServicesVM Private IP: {core_nic_updated.ip_configurations[0].private_ip_address}")
    print(f"ManufacturingVM Private IP: {mfg_nic_updated.ip_configurations[0].private_ip_address}")
    print("=" * 50)


if __name__ == "__main__":
    main()
