"""Identity of this service, used in the OpenAPI document and for role names."""

NAME = "inventory-api"
DESCRIPTION = "inventory-api"
VERSION = "0.1.0"


class Roles:
    """Keycloak client roles created by the scaffolder (service contract, "Auth")."""

    read = f"{NAME}:read"
    write = f"{NAME}:write"
