"""Tests for the semantic layer wrapper. Run after `dbt build` in retail_analytics/:
    pytest -q semantic_mcp/tests
"""
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "semantic_mcp"))
from semantic_layer import SemanticLayer, UnsafeFilter, check_filter  # noqa: E402

DB = ROOT / "retail_analytics" / "retail_analytics.duckdb"

pytestmark = pytest.mark.skipif(not DB.exists(), reason="run `dbt build` in retail_analytics/ first")


RAW_SQL = {
    "net_sales": "select sum(ftt_net_sales_value) from marts.fct_sales",
    "aov_by_store": """
        select s.store_name,
               sum(f.ftt_net_sales_value)
               / count(distinct case when f.order_status = 'completed' then f.order_id end)
        from marts.fct_sales f join marts.dim_store s using (store_id)
        group by 1 order by 1
    """,
}


@pytest.fixture(scope="module")
def raw():
    # Read the expected values BEFORE MetricFlow opens the file: DuckDB allows only one
    # connection configuration per file in a process.
    con = duckdb.connect(str(DB), read_only=True)
    try:
        return {k: con.execute(q).fetchall() for k, q in RAW_SQL.items()}
    finally:
        con.close()


@pytest.fixture(scope="module")
def sl(raw):
    return SemanticLayer(ROOT / "retail_analytics")


def test_lists_governed_metrics(sl):
    names = {m["name"] for m in sl.list_metrics()}
    assert {"net_sales", "orders", "average_order_value", "return_rate", "net_sales_yoy_growth"} <= names


def test_dimensions_include_store_and_time(sl):
    names = {d["name"] for d in sl.list_dimensions(["net_sales"])}
    assert {"store__store_name", "product__category", "metric_time__month"} <= names


def test_net_sales_matches_raw_sql(sl, raw):
    got = sl.query(["net_sales"])["rows"][0][0]
    want = raw["net_sales"][0][0]
    assert got == pytest.approx(float(want), rel=1e-9)


def test_ratio_metric_is_ratio_of_sums_not_average_of_ratios(sl, raw):
    r = sl.query(["average_order_value"], group_by=["store__store_name"], order_by=["store__store_name"])
    want = raw["aov_by_store"]
    assert len(r["rows"]) == len(want)
    for (name, aov), (wname, waov) in zip(r["rows"], want):
        assert name == wname and aov == pytest.approx(float(waov), rel=1e-9)


def test_filter_and_sql_are_returned(sl):
    r = sl.query(
        ["net_sales"],
        group_by=["store__channel"],
        where=["{{ Dimension('store__channel') }} = 'online'"],
    )
    assert [row[0] for row in r["rows"]] == ["online"]
    assert "select" in r["sql"].lower()


def test_dimension_values(sl):
    assert "online" in sl.dimension_values(["net_sales"], "store__channel")


def test_explain_does_not_run(sl):
    assert "select" in sl.explain(["orders"], group_by=["metric_time__month"]).lower()


@pytest.mark.parametrize(
    "bad",
    ["1=1; drop table x", "{{ Dimension('store__state') }} = 'OH' -- x", "x in (select * from read_csv('a'))"],
)
def test_unsafe_filters_are_rejected(bad):
    with pytest.raises(UnsafeFilter):
        check_filter(bad)
