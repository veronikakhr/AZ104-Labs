from azure.identity import DefaultAzureCredential
from azure.mgmt.network import NetworkManagementClient

SUBSCRIPTION_ID = "138d1de6-83b0-4009-91e0-66fc8dd96982"
RESOURCE_GROUP  = "az104-rg6"
LOCATION        = "westus"
VNET_NAME       = "az104-06-vnet1"
APPGW_NAME      = "az104-appgw"

net_client = NetworkManagementClient(DefaultAzureCredential(), SUBSCRIPTION_ID)

print("Створення Application Gateway...")

appgw_subnet = net_client.subnets.get(RESOURCE_GROUP, VNET_NAME, "subnet-appgw")
vm1_ip = net_client.network_interfaces.get(RESOURCE_GROUP, "az104-06-vm1-nic").ip_configurations[0].private_ip_address
vm2_ip = net_client.network_interfaces.get(RESOURCE_GROUP, "az104-06-vm2-nic").ip_configurations[0].private_ip_address

print(f"  vm1 IP: {vm1_ip}")
print(f"  vm2 IP: {vm2_ip}")

print("  Створення публічного IP для AppGW...")
gw_pip = net_client.public_ip_addresses.begin_create_or_update(
    RESOURCE_GROUP, "az104-gwpip",
    {
        "location": LOCATION,
        "sku": {"name": "Standard"},
        "public_ip_allocation_method": "Static",
    },
).result()
print(f"AppGW IP: {gw_pip.ip_address}")

base = (
    f"/subscriptions/{SUBSCRIPTION_ID}/resourceGroups/{RESOURCE_GROUP}"
    f"/providers/Microsoft.Network/applicationGateways/{APPGW_NAME}"
)

def ref(kind, name):
    return {"id": f"{base}/{kind}/{name}"}

print("  Розгортання AppGW...")
net_client.application_gateways.begin_create_or_update(
    RESOURCE_GROUP, APPGW_NAME,
    {
        "location": LOCATION,
        "sku": {"name": "Standard_v2", "tier": "Standard_v2", "capacity": 2},
        "gateway_ip_configurations": [{
            "name": "appgw-ipconfig",
            "subnet": {"id": appgw_subnet.id},
        }],
        "frontend_ip_configurations": [{
            "name": "appgw-feip",
            "public_ip_address": {"id": gw_pip.id},
        }],
        "frontend_ports": [{"name": "port_80", "port": 80}],
        "backend_address_pools": [
            {"name": "az104-appgwbe", "backend_addresses": [{"ip_address": vm1_ip}, {"ip_address": vm2_ip}]},
            {"name": "az104-imagebe", "backend_addresses": [{"ip_address": vm1_ip}]},
            {"name": "az104-videobe", "backend_addresses": [{"ip_address": vm2_ip}]},
        ],
        "backend_http_settings_collection": [{
            "name": "az104-http",
            "port": 80,
            "protocol": "Http",
            "cookie_based_affinity": "Disabled",
            "request_timeout": 30,
        }],
        "http_listeners": [{
            "name": "az104-listener",
            "frontend_ip_configuration": ref("frontendIPConfigurations", "appgw-feip"),
            "frontend_port": ref("frontendPorts", "port_80"),
            "protocol": "Http",
        }],
        "url_path_maps": [{
            "name": "az104-pathmap",
            "default_backend_address_pool": ref("backendAddressPools", "az104-appgwbe"),
            "default_backend_http_settings": ref("backendHttpSettingsCollection", "az104-http"),
            "path_rules": [
                {
                    "name": "images",
                    "paths": ["/image/*"],
                    "backend_address_pool": ref("backendAddressPools", "az104-imagebe"),
                    "backend_http_settings": ref("backendHttpSettingsCollection", "az104-http"),
                },
                {
                    "name": "videos",
                    "paths": ["/video/*"],
                    "backend_address_pool": ref("backendAddressPools", "az104-videobe"),
                    "backend_http_settings": ref("backendHttpSettingsCollection", "az104-http"),
                },
            ],
        }],
        "request_routing_rules": [{
            "name": "az104-gwrule",
            "rule_type": "PathBasedRouting",
            "priority": 10,
            "http_listener": ref("httpListeners", "az104-listener"),
            "url_path_map": ref("urlPathMaps", "az104-pathmap"),
        }],
    },
).result()

print(f"\nApplication Gateway готовий!")
print(f"  http://{gw_pip.ip_address}/")
print(f"  http://{gw_pip.ip_address}/image/")
print(f"  http://{gw_pip.ip_address}/video/")
