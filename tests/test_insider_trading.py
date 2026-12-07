"""CIK serialization and Workspace column formatting."""

import pytest

from openbb_fmp.models.insider_trading import FMPInsiderTradingData


@pytest.mark.parametrize(
    "owner,company,expected_owner,expected_company",
    [
        ("0001059235", "0000320193", "0001059235", "0000320193"),
        (1059235, 320193, "1059235", "320193"),
        (None, None, None, None),
    ],
)
def test_cik_serialization(owner, company, expected_owner, expected_company):
    row = FMPInsiderTradingData.model_validate(
        {"reportingCik": owner, "cik": company}
    ).model_dump(mode="json")

    assert row["owner_cik"] == expected_owner
    assert row["company_cik"] == expected_company


def test_cik_widget_columns():
    from openbb_core.api.rest_api import app
    from openbb_platform_api.utils.widgets import build_json

    from openbb_fmp.catalog import build_catalog

    schema = app.openapi()
    catalog = build_catalog(schema)
    widget = build_json(schema, [])[catalog.model_widgets["InsiderTrading"]]
    columns = widget["data"]["table"]["columnsDefs"]

    assert [column["field"] for column in columns] == list(
        FMPInsiderTradingData.model_fields
    )
    for column in columns:
        if column["field"] in ("owner_cik", "company_cik"):
            assert column["cellDataType"] == "text"
            assert column["formatterFn"] == "none"
