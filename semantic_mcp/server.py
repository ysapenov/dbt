"""MCP server that lets an AI agent query the retail_analytics metrics through MetricFlow.

Run it (after `dbt build` in retail_analytics/):
    python semantic_mcp/server.py            # stdio, for Claude Code / Claude Desktop / any MCP client

Tools:
    list_metrics       governed metric names, types and definitions
    list_dimensions    group-by names valid for a set of metrics
    dimension_values   distinct values of a dimension (for building filters)
    query_metrics      run a metric query; returns rows AND the SQL MetricFlow generated
    explain_query      the SQL only, without running it

The agent never writes SQL. It picks metrics and dimensions, so "net sales" means exactly
what models/semantic/_metrics.yml says, every time.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semantic_layer import SemanticLayer  # noqa: E402

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

mcp = MCPServer(
    "retail-metrics",
    instructions=(
        "Answer retail business questions with governed metrics. Call list_metrics first, then "
        "list_dimensions for the metrics you need, then query_metrics. Do not invent metric or "
        "dimension names. Time grains: metric_time__day|week|month|quarter|year. "
        "Filters use MetricFlow syntax, for example "
        "\"{{ Dimension('store__state') }} = 'OH'\" or "
        "\"{{ TimeDimension('metric_time', 'day') }} >= '2025-06-01'\"."
    ),
)


@lru_cache(maxsize=1)
def layer() -> SemanticLayer:
    return SemanticLayer()


@mcp.tool(annotations=READ_ONLY)
def list_metrics() -> list[dict]:
    """List every governed metric: name, label, type and definition."""
    return layer().list_metrics()


@mcp.tool(annotations=READ_ONLY)
def list_dimensions(metrics: list[str]) -> list[dict]:
    """List the group-by names that are valid for ALL of the given metrics."""
    return layer().list_dimensions(metrics)


@mcp.tool(annotations=READ_ONLY)
def dimension_values(metrics: list[str], dimension: str) -> list[str]:
    """Distinct values of one dimension (e.g. store__store_name), to build exact filters."""
    return layer().dimension_values(metrics, dimension)


@mcp.tool(annotations=READ_ONLY)
def query_metrics(
    metrics: list[str],
    group_by: list[str] | None = None,
    where: list[str] | None = None,
    order_by: list[str] | None = None,
    limit: int = 100,
) -> dict:
    """Query metrics. order_by takes names, prefix '-' for descending (e.g. '-net_sales').
    Returns columns, rows (max 500) and the SQL that MetricFlow generated."""
    return layer().query(metrics, group_by, where, order_by, limit)


@mcp.tool(annotations=READ_ONLY)
def explain_query(
    metrics: list[str],
    group_by: list[str] | None = None,
    where: list[str] | None = None,
    order_by: list[str] | None = None,
    limit: int = 100,
) -> str:
    """Return the SQL MetricFlow would run for this query, without running it."""
    return layer().explain(metrics, group_by, where, order_by, limit)


if __name__ == "__main__":
    mcp.run()
