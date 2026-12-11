import json
from functools import lru_cache

from app.config import settings

# Explicit downgrade chains for tiers that aren't ordered by a shared
# numeric spec (unlike compute, which we can sort by hourly_rate within
# a vcpu/memory "category").
STORAGE_DOWNGRADE_CHAIN = {
    "Premium_SSD": "Standard_SSD",
    "Standard_SSD": "Standard_HDD",
    "Blob_Hot": "Blob_Cool",
    "Blob_Cool": "Blob_Archive",
}

DATABASE_DOWNGRADE_CHAIN = {
    "SQL_Database_Premium": "SQL_Database_Standard",
    "SQL_Database_Standard": "SQL_Database_Basic",
}


@lru_cache
def load_pricing() -> dict:
    with open(settings.pricing_path) as f:
        return json.load(f)


def get_compute_rate(instance_type: str) -> tuple[float, str] | None:
    pricing = load_pricing()
    for row in pricing["compute"]:
        if row["instance_type"] == instance_type:
            return row["hourly_rate"], row["category"]
    return None


def get_storage_rate(storage_type: str) -> float | None:
    pricing = load_pricing()
    for row in pricing["storage"]:
        if row["storage_type"] == storage_type:
            return row["rate"]
    return None


def get_database_rate(service: str) -> float | None:
    pricing = load_pricing()
    for row in pricing["database"]:
        if row["service"] == service:
            return row["rate"]
    return None


def find_cheaper_compute(instance_type: str) -> tuple[str, float] | None:
    """Returns the next cheaper instance type within the same category
    (burstable, general_purpose, ...), or None if this is already the
    cheapest in its category."""
    current = get_compute_rate(instance_type)
    if current is None:
        return None
    current_rate, category = current

    pricing = load_pricing()
    same_category = sorted(
        (row for row in pricing["compute"] if row["category"] == category),
        key=lambda row: row["hourly_rate"],
    )
    cheaper_options = [row for row in same_category if row["hourly_rate"] < current_rate]
    if not cheaper_options:
        return None

    best = cheaper_options[-1]  # largest instance that is still cheaper
    return best["instance_type"], best["hourly_rate"]


def find_cheaper_storage(storage_type: str) -> tuple[str, float] | None:
    cheaper_type = STORAGE_DOWNGRADE_CHAIN.get(storage_type)
    if cheaper_type is None:
        return None
    rate = get_storage_rate(cheaper_type)
    if rate is None:
        return None
    return cheaper_type, rate


def find_cheaper_database(service: str) -> tuple[str, float] | None:
    cheaper_service = DATABASE_DOWNGRADE_CHAIN.get(service)
    if cheaper_service is None:
        return None
    rate = get_database_rate(cheaper_service)
    if rate is None:
        return None
    return cheaper_service, rate


def get_region_multiplier(region: str) -> float:
    pricing = load_pricing()
    return pricing["region_multiplier"].get(region, 1.0)
