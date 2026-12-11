import pytest

from app.services.data_processing import DatasetValidationError, parse_and_validate_csv

VALID_CSV = (
    b"timestamp,cloud_provider,region,service,resource_id,resource_type,"
    b"instance_type,cpu_utilization,memory_utilization,network_in,network_out,"
    b"storage_used,running_hours,request_count,cost\n"
    b"2026-01-01,azure,eastus,Virtual Machines,vm-0001,vm,D2s_v5,"
    b"45.0,50.0,10.0,20.0,100.0,24.0,5000,120.5\n"
)


def test_parse_valid_csv():
    df = parse_and_validate_csv(VALID_CSV)
    assert len(df) == 1
    assert df.iloc[0]["cost"] == 120.5
    assert df.iloc[0]["request_count"] == 5000


def test_missing_column_rejected():
    bad_csv = b"timestamp,cloud_provider\n2026-01-01,azure\n"
    with pytest.raises(DatasetValidationError, match="Missing required column"):
        parse_and_validate_csv(bad_csv)


def test_non_numeric_value_rejected():
    bad_csv = VALID_CSV.replace(b"120.5", b"not-a-number")
    with pytest.raises(DatasetValidationError, match="Non-numeric"):
        parse_and_validate_csv(bad_csv)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (b"120.5", b"-1", "cannot be negative"),
        (b"45.0", b"101", "between 0 and 100"),
        (b"24.0", b"25", "between 0 and 24"),
        (b"5000", b"1.5", "whole numbers"),
        (b"120.5", b"inf", "Non-numeric or missing"),
    ],
)
def test_rejects_out_of_range_or_non_finite_values(old, new, message):
    with pytest.raises(DatasetValidationError, match=message):
        parse_and_validate_csv(VALID_CSV.replace(old, new, 1))


def test_rejects_empty_identifiers():
    with pytest.raises(DatasetValidationError, match="non-empty"):
        parse_and_validate_csv(VALID_CSV.replace(b"vm-0001", b"   "))


def test_rejects_csv_over_row_limit():
    row = VALID_CSV.splitlines()[1]
    oversized = VALID_CSV.splitlines()[0] + b"\n" + b"\n".join([row] * 100_001)
    with pytest.raises(DatasetValidationError, match="100,000 row limit"):
        parse_and_validate_csv(oversized)


def test_empty_csv_rejected():
    header_only = VALID_CSV.split(b"\n")[0] + b"\n"
    with pytest.raises(DatasetValidationError, match="no data rows"):
        parse_and_validate_csv(header_only)


def test_accepts_gb_suffixed_column_aliases():
    """Uploaders shouldn't have to rename network_in_gb/network_out_gb/
    storage_used_gb to the internal network_in/network_out/storage_used
    names themselves."""
    aliased_csv = (
        b"timestamp,cloud_provider,region,service,resource_id,resource_type,"
        b"instance_type,cpu_utilization,memory_utilization,network_in_gb,network_out_gb,"
        b"storage_used_gb,running_hours,request_count,cost\n"
        b"2026-01-01,azure,eastus,Virtual Machines,vm-0001,vm,D2s_v5,"
        b"45.0,50.0,11.0,22.0,150.0,24.0,5000,120.5\n"
    )
    df = parse_and_validate_csv(aliased_csv)
    assert len(df) == 1
    assert df.iloc[0]["network_in"] == 11.0
    assert df.iloc[0]["network_out"] == 22.0
    assert df.iloc[0]["storage_used"] == 150.0
    # The alias names themselves should not leak into the normalized output.
    assert "network_in_gb" not in df.columns
    assert "storage_used_gb" not in df.columns


def test_alias_matching_is_case_and_whitespace_insensitive():
    aliased_csv = (
        b"timestamp,cloud_provider,region,service,resource_id,resource_type,"
        b"instance_type,cpu_utilization,memory_utilization, Network_In_GB ,NETWORK_OUT_GB,"
        b"storage_used_gb,running_hours,request_count,cost\n"
        b"2026-01-01,azure,eastus,Virtual Machines,vm-0001,vm,D2s_v5,"
        b"45.0,50.0,11.0,22.0,150.0,24.0,5000,120.5\n"
    )
    df = parse_and_validate_csv(aliased_csv)
    assert df.iloc[0]["network_in"] == 11.0
    assert df.iloc[0]["network_out"] == 22.0


def test_canonical_column_wins_when_both_alias_and_canonical_present():
    """If a CSV somehow has both 'network_in' and 'network_in_gb', trust the
    canonical column and ignore the alias rather than silently overwriting it
    (which would create an ambiguous duplicate column)."""
    csv_with_both = (
        b"timestamp,cloud_provider,region,service,resource_id,resource_type,"
        b"instance_type,cpu_utilization,memory_utilization,network_in,network_in_gb,network_out,"
        b"storage_used,running_hours,request_count,cost\n"
        b"2026-01-01,azure,eastus,Virtual Machines,vm-0001,vm,D2s_v5,"
        b"45.0,50.0,10.0,999.0,20.0,100.0,24.0,5000,120.5\n"
    )
    df = parse_and_validate_csv(csv_with_both)
    assert df.iloc[0]["network_in"] == 10.0
