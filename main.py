import time
from azure.identity import DefaultAzureCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network.models import NetworkSecurityGroup, SecurityRule

SUBSCRIPTION_ID = "138d1de6-83b0-4009-91e0-66fc8dd96982"
RESOURCE_GROUP  = "az104-rg6"
LOCATION        = "westus"
ADMIN_USERNAME  = "localadmin"
ADMIN_PASSWORD  = "Az104Lab!Secure2024"

VNET_NAME  = "az104-06-vnet1"
NSG_NAME   = "az104-06-nsg"
LB_NAME    = "az104-lb"

credential  = DefaultAzureCredential()
rg_client   = ResourceManagementClient(credential, SUBSCRIPTION_ID)
net_client  = NetworkManagementClient(credential, SUBSCRIPTION_ID)
comp_client = ComputeManagementClient(credential, SUBSCRIPTION_ID)


def create_resource_group():
    print("\n[1/6] Resource Group...")
    rg_client.resource_groups.create_or_update(RESOURCE_GROUP, {"location": LOCATION})
    print(f"  ✓ {RESOURCE_GROUP}")


def create_nsg():
    print("\n[2/6] NSG...")
    result = net_client.network_security_groups.begin_create_or_update(
        RESOURCE_GROUP, NSG_NAME,
        NetworkSecurityGroup(
            location=LOCATION,
            security_rules=[
                SecurityRule(
                    name="Allow-HTTP",
                    priority=100, protocol="Tcp", access="Allow",
                    direction="Inbound",
                    source_address_prefix="*", source_port_range="*",
                    destination_address_prefix="*", destination_port_range="80",
                ),
                SecurityRule(
                    name="Allow-RDP",
                    priority=110, protocol="Tcp", access="Allow",
                    direction="Inbound",
                    source_address_prefix="*", source_port_range="*",
                    destination_address_prefix="*", destination_port_range="3389",
                ),
            ],
        ),
    ).result()
    print(f" {NSG_NAME}")
    return result.id


def create_vnet(nsg_id):
    print("\n[3/6] VNet + підмережі...")
    net_client.virtual_networks.begin_create_or_update(
        RESOURCE_GROUP, VNET_NAME,
        {
            "location": LOCATION,
            "address_space": {"address_prefixes": ["10.60.0.0/22"]},
            "subnets": [
                {"name": "subnet1",      "address_prefix": "10.60.1.0/24", "network_security_group": {"id": nsg_id}},
                {"name": "subnet2",      "address_prefix": "10.60.2.0/24", "network_security_group": {"id": nsg_id}},
                {"name": "subnet-appgw", "address_prefix": "10.60.3.224/27"},
            ],
        },
    ).result()
    print(f" {VNET_NAME}")


def find_vm_size():
    candidates = [
        "Standard_D2s_v3",
        "Standard_D2as_v6",
        "Standard_D2s_v6",
        "Standard_D2ads_v6",
        "Standard_F2as_v6",
    ]
    all_sizes = {
        sku.name
        for sku in comp_client.resource_skus.list(filter=f"location eq '{LOCATION}'")
        if sku.resource_type == "virtualMachines"
    }
    for size in candidates:
        if size in all_sizes:
            print(f"Розмір: {size}")
            return size
    raise RuntimeError("Немає доступного розміру ВМ.")


def create_vm(name, subnet_name, private_ip, vm_size):
    print(f"{name}...")
    subnet = net_client.subnets.get(RESOURCE_GROUP, VNET_NAME, subnet_name)

    nic = net_client.network_interfaces.begin_create_or_update(
        RESOURCE_GROUP, f"{name}-nic",
        {
            "location": LOCATION,
            "ip_configurations": [{
                "name": "ipconfig1",
                "subnet": {"id": subnet.id},
                "private_ip_address": private_ip,
                "private_ip_allocation_method": "Static",
            }],
        },
    ).result()

    comp_client.virtual_machines.begin_create_or_update(
        RESOURCE_GROUP, name,
        {
            "location": LOCATION,
            "hardware_profile": {"vm_size": vm_size},
            "storage_profile": {
                "image_reference": {
                    "publisher": "MicrosoftWindowsServer",
                    "offer": "WindowsServer",
                    "sku": "2019-Datacenter",
                    "version": "latest",
                },
                "os_disk": {
                    "create_option": "FromImage",
                    "managed_disk": {"storage_account_type": "Standard_LRS"},
                },
            },
            "os_profile": {
                "computer_name": name,
                "admin_username": ADMIN_USERNAME,
                "admin_password": ADMIN_PASSWORD,
            },
            "network_profile": {
                "network_interfaces": [{"id": nic.id, "primary": True}]
            },
        },
    ).result()
    print(f"{name}")


def deploy_vms():
    print("\n[4/6] Віртуальні машини...")
    vm_size = find_vm_size()
    for name, subnet, ip in [
        ("az104-06-vm1", "subnet1", "10.60.1.4"),
        ("az104-06-vm2", "subnet2", "10.60.2.4"),
    ]:
        create_vm(name, subnet, ip, vm_size)
    print("ВМ розгорнуто")


def install_iis():
    print("\n[5/6] IIS...")
    scripts = {
        "az104-06-vm1": (
            "Install-WindowsFeature -name Web-Server -IncludeManagementTools; "
            "New-Item -ItemType Directory -Force -Path C:\\inetpub\\wwwroot\\image; "
            "Set-Content -Path C:\\inetpub\\wwwroot\\index.html "
            "-Value '<h1>Hello World from az104-06-vm1</h1>'; "
            "Set-Content -Path C:\\inetpub\\wwwroot\\image\\index.html "
            "-Value '<h1>Images served from az104-06-vm1</h1>'"
        ),
        "az104-06-vm2": (
            "Install-WindowsFeature -name Web-Server -IncludeManagementTools; "
            "New-Item -ItemType Directory -Force -Path C:\\inetpub\\wwwroot\\video; "
            "Set-Content -Path C:\\inetpub\\wwwroot\\index.html "
            "-Value '<h1>Hello World from az104-06-vm2</h1>'; "
            "Set-Content -Path C:\\inetpub\\wwwroot\\video\\index.html "
            "-Value '<h1>Videos served from az104-06-vm2</h1>'"
        ),
    }
    for vm_name, script in scripts.items():
        print(f"{vm_name}...")
        comp_client.virtual_machine_extensions.begin_create_or_update(
            RESOURCE_GROUP, vm_name, "InstallIIS",
            {
                "location": LOCATION,
                "publisher": "Microsoft.Compute",
                "type_properties_type": "CustomScriptExtension",
                "type_handler_version": "1.10",
                "auto_upgrade_minor_version": True,
                "settings": {
                    "commandToExecute": f'powershell -ExecutionPolicy Unrestricted -Command "{script}"'
                },
            },
        ).result()
        print(f"{vm_name}")
    print("IIS готово")


def create_load_balancer():
    print(f"\n[6/6] Load Balancer...")

    lb_pip = net_client.public_ip_addresses.begin_create_or_update(
        RESOURCE_GROUP, "az104-lbpip",
        {"location": LOCATION, "sku": {"name": "Standard"}, "public_ip_allocation_method": "Static"},
    ).result()
    print(f"LB IP: {lb_pip.ip_address}")

    base = (
        f"/subscriptions/{SUBSCRIPTION_ID}/resourceGroups/{RESOURCE_GROUP}"
        f"/providers/Microsoft.Network/loadBalancers/{LB_NAME}"
    )

    net_client.load_balancers.begin_create_or_update(
        RESOURCE_GROUP, LB_NAME,
        {
            "location": LOCATION,
            "sku": {"name": "Standard"},
            "frontend_ip_configurations": [{
                "name": "az104-fe",
                "public_ip_address": {"id": lb_pip.id},
            }],
            "backend_address_pools": [{"name": "az104-be"}],
            "probes": [{
                "name": "az104-hp",
                "protocol": "Tcp",
                "port": 80,
                "interval_in_seconds": 5,
                "number_of_probes": 2,
            }],
            "load_balancing_rules": [{
                "name": "az104-lbrule",
                "frontend_ip_configuration": {"id": f"{base}/frontendIPConfigurations/az104-fe"},
                "backend_address_pool": {"id": f"{base}/backendAddressPools/az104-be"},
                "probe": {"id": f"{base}/probes/az104-hp"},
                "protocol": "Tcp",
                "frontend_port": 80,
                "backend_port": 80,
                "idle_timeout_in_minutes": 4,
                "enable_floating_ip": False,
            }],
        },
    ).result()
    print(f"{LB_NAME}")

    be_pool = net_client.load_balancer_backend_address_pools.get(RESOURCE_GROUP, LB_NAME, "az104-be")
    for vm_name in ["az104-06-vm1", "az104-06-vm2"]:
        nic = net_client.network_interfaces.get(RESOURCE_GROUP, f"{vm_name}-nic")
        ip_cfg = nic.ip_configurations[0]
        if not ip_cfg.load_balancer_backend_address_pools:
            ip_cfg.load_balancer_backend_address_pools = []
        ip_cfg.load_balancer_backend_address_pools.append({"id": be_pool.id})
        net_client.network_interfaces.begin_create_or_update(
            RESOURCE_GROUP, f"{vm_name}-nic", nic
        ).result()
    print("vm1, vm2 у backend pool")
    return lb_pip.ip_address


def main():
    create_resource_group()
    nsg_id = create_nsg()
    create_vnet(nsg_id)
    deploy_vms()

    print("\nЧекаємо 90 секунд поки ВМ запустяться...")
    time.sleep(90)

    install_iis()
    lb_ip = create_load_balancer()

    print("\n" + "=" * 55)
    print(f"  Load Balancer : http://{lb_ip}/")
    print("=" * 55)
    print("\nTasks 1 & 2 виконано!")


if __name__ == "__main__":
    main()
