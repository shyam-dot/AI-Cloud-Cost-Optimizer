from app.services import pricing_service


def test_get_compute_rate_known_instance():
    result = pricing_service.get_compute_rate("D4s_v5")
    assert result is not None
    rate, category = result
    assert rate == 15.8
    assert category == "general_purpose"


def test_get_compute_rate_unknown_instance():
    assert pricing_service.get_compute_rate("does-not-exist") is None


def test_find_cheaper_compute_returns_next_tier_down():
    result = pricing_service.find_cheaper_compute("D8s_v5")
    assert result is not None
    new_type, new_rate = result
    assert new_type == "D4s_v5"
    assert new_rate < 31.6


def test_find_cheaper_compute_smallest_tier_returns_none():
    assert pricing_service.find_cheaper_compute("B1s") is None


def test_find_cheaper_storage_chain():
    assert pricing_service.find_cheaper_storage("Premium_SSD") == ("Standard_SSD", 6.5)
    assert pricing_service.find_cheaper_storage("Standard_HDD") is None


def test_find_cheaper_database_chain():
    result = pricing_service.find_cheaper_database("SQL_Database_Premium")
    assert result is not None
    assert result[0] == "SQL_Database_Standard"
    assert pricing_service.find_cheaper_database("CosmosDB_RU") is None
