from azure.identity import DefaultAzureCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.storage.models import (
    LegalHold,
    StorageAccountCreateParameters, Sku, Kind,
    StorageAccountUpdateParameters, NetworkRuleSet,
    VirtualNetworkRule, IPRule, DefaultAction,
    ManagementPolicy, ManagementPolicySchema, ManagementPolicyRule,
    ManagementPolicyDefinition, ManagementPolicyBaseBlob,
    ManagementPolicyAction, ManagementPolicyFilter,
    BlobServiceProperties, DeleteRetentionPolicy,
)
import time, random, string

SUBSCRIPTION_ID = "138d1de6-83b0-4009-91e0-66fc8dd96982"
RESOURCE_GROUP  = "az104-rg07"
LOCATION        = "eastus"
VNET_NAME       = "vnet1"

def random_suffix():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))

STORAGE_NAME = f"az104stor{random_suffix()}"

credential   = DefaultAzureCredential()
rg_client    = ResourceManagementClient(credential, SUBSCRIPTION_ID)
stor_client  = StorageManagementClient(credential, SUBSCRIPTION_ID)
net_client   = NetworkManagementClient(credential, SUBSCRIPTION_ID)

def create_resource_group():
    print("\n[1/6] Resource Group...")
    rg_client.resource_groups.create_or_update(RESOURCE_GROUP, {"location": LOCATION})
    print(f"{RESOURCE_GROUP}")

def create_storage_account():
    print(f"\n[2/6] Storage Account '{STORAGE_NAME}'...")
    poller = stor_client.storage_accounts.begin_create(
        RESOURCE_GROUP, STORAGE_NAME,
        StorageAccountCreateParameters(
            sku=Sku(name="Standard_GRS"),
            kind=Kind.STORAGE_V2,
            location=LOCATION,
            allow_blob_public_access=False,
            public_network_access="Enabled", 
            network_rule_set=NetworkRuleSet(
                default_action=DefaultAction.ALLOW,
                bypass="AzureServices",
            ),
        ),
    )
    account = poller.result()
    print(f"{STORAGE_NAME} створено (GRS)")
    return account

def configure_lifecycle_policy():
    print("\n[3/6] Lifecycle Policy (Movetocool)...")
    try:
        stor_client.management_policies.create_or_update(
            RESOURCE_GROUP, STORAGE_NAME, "default",
            ManagementPolicy(
                policy=ManagementPolicySchema(
                    rules=[
                        ManagementPolicyRule(
                            name="Movetocool",
                            enabled=True,
                            type="Lifecycle",
                            definition=ManagementPolicyDefinition(
                                actions=ManagementPolicyAction(
                                    base_blob=ManagementPolicyBaseBlob(
                                        tier_to_cool={"days_after_modification_greater_than": 30}
                                    )
                                ),
                                filters=ManagementPolicyFilter(blob_types=["blockBlob"]),
                            ),
                        )
                    ]
                )
            ),
        )
        print("Правило Movetocool налаштовано")
    except Exception as e:
        print(f"Помилка політики: {e}")

def create_blob_container():
    print("\n[4/6] Blob Container 'data'...")
    try:
        stor_client.blob_containers.create(RESOURCE_GROUP, STORAGE_NAME, "data", {})
        print("Контейнер 'data' створено")

        lh = LegalHold(tags=["LegalHoldTag1"])
        stor_client.blob_containers.set_legal_hold(RESOURCE_GROUP, STORAGE_NAME, "data", lh)
        print("Legal Hold встановлено (Tag: LegalHoldTag1)")

        stor_client.blob_services.set_service_properties(
            RESOURCE_GROUP, 
            STORAGE_NAME, 
            "default", 
            BlobServiceProperties(
                delete_retention_policy=DeleteRetentionPolicy(enabled=True, days=7),
                is_versioning_enabled=False,
            )
        )
        print("Soft delete налаштовано: 7 днів")

    except Exception as e:
        print(f"Помилка контейнера або сервісу: {e}")

def create_file_share():
    print("\n[5/6] File Share 'share1'...")
    try:
        stor_client.file_shares.create(RESOURCE_GROUP, STORAGE_NAME, "share1", {"share_quota": 5120})
        print("File share 'share1' створено")
    except Exception as e:
        print(f"Помилка File Share: {e}")

def create_vnet_and_restrict_access():
    print(f"\n[6/6] VNet '{VNET_NAME}' + обмеження доступу...")
    
    net_client.virtual_networks.begin_create_or_update(
        RESOURCE_GROUP, VNET_NAME,
        {
            "location": LOCATION,
            "address_space": {"address_prefixes": ["10.0.0.0/16"]},
            "subnets": [{
                "name": "default",
                "address_prefix": "10.0.0.0/24",
                "service_endpoints": [{"service": "Microsoft.Storage"}],
            }],
        },
    ).result()
    
    subnet = net_client.subnets.get(RESOURCE_GROUP, VNET_NAME, "default")

    stor_client.storage_accounts.update(
        RESOURCE_GROUP, STORAGE_NAME,
        StorageAccountUpdateParameters(
            network_rule_set=NetworkRuleSet(
                default_action=DefaultAction.DENY,
                bypass="AzureServices",
                virtual_network_rules=[
                    VirtualNetworkRule(virtual_network_resource_id=subnet.id, action="Allow")
                ],
            ),
        ),
    )
    print("Доступ обмежено: дозволено тільки з vnet1/default")

def print_results():
    keys = stor_client.storage_accounts.list_keys(RESOURCE_GROUP, STORAGE_NAME)
    key  = keys.keys[0].value
    print("\n" + "=" * 60)
    print(f"  Storage Account : {STORAGE_NAME}")
    print(f"  Resource Group  : {RESOURCE_GROUP}")
    print(f"  Blob container  : data")
    print(f"  File share      : share1")
    print(f"  VNet            : {VNET_NAME}")
    print("=" * 60)
    print(f"\n  Access Key: {key[:30]}...")
    print("\nLab 07 виконано успішно!")

def main():

    create_resource_group()
    create_storage_account()
    configure_lifecycle_policy()
    create_blob_container()
    create_file_share()
    create_vnet_and_restrict_access()
    print_results()

if __name__ == "__main__":
    main()