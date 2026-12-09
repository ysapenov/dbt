"""A thin, read-only wrapper around the MetricFlow engine for the retail_analytics dbt project.

The MCP server (server.py) exposes these methods as tools, and the tests call them directly.
Agents never write SQL against the tables: they ask for metrics by name, grouped by
dimensions, and MetricFlow generates the SQL from the governed definitions in
retail_analytics/models/semantic/.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import decimal
import os
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(os.getenv("DBT_PROJECT_DIR", Path(__file__).resolve().parents[1] / "retail_analytics"))
MAX_ROWS = 500

# where filters are compiled into SQL, so block anything that could change data or reach files.
_FORBIDDEN = re.compile(
    r";|--|/\*|\b(insert|update|delete|drop|create|alter|attach|detach|copy|export|install|load|pragma|call|set|"
    r"read_csv|read_parquet|read_json|read_text|read_blob|glob)\b",
    re.IGNORECASE,
)


class UnsafeFilter(ValueError):
    pass


def check_filter(where: str) -> str:
    if _FORBIDDEN.search(where):
        raise UnsafeFilter(f"Filter not allowed: {where!r}")
    return where


def _cell(v: Any) -> Any:
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    return str(v)


class SemanticLayer:
    def __init__(self, project_dir: Path | str = PROJECT_DIR):
        from dbt_metricflow.cli.cli_configuration import CLIConfiguration

        self.project_dir = Path(project_dir)
        self._cfg = CLIConfiguration()
        # dbt prints to stdout while it loads; stdout belongs to the MCP protocol, so send it to stderr.
        cwd = os.getcwd()
        try:
            os.chdir(self.project_dir)  # profiles.yml uses a relative path to the DuckDB file
            with contextlib.redirect_stdout(sys.stderr):
                self._cfg.setup(
                    dbt_profiles_path=self.project_dir,
                    dbt_project_path=self.project_dir,
                    configure_file_logging=False,
                )
                self._engine = self._cfg.mf
        finally:
            os.chdir(cwd)

    # ---- discovery ----
    def list_metrics(self) -> list[dict]:
        with contextlib.redirect_stdout(sys.stderr):
            metrics = self._engine.list_metrics(include_dimensions=False)
        return sorted(
            (
                {
                    "name": m.name,
                    "label": m.label,
                    "type": str(m.type.value),
                    "description": " ".join((m.description or "").split()),
                }
                for m in metrics
            ),
            key=lambda d: d["name"],
        )

    def list_dimensions(self, metrics: list[str]) -> list[dict]:
        """Group-by names that work for ALL the given metrics (e.g. store__store_name, metric_time__month)."""
        with contextlib.redirect_stdout(sys.stderr):
            dims = self._engine.simple_dimensions_for_metrics(metrics)
        out, seen = [], set()
        for d in dims:
            if d.dunder_name in seen:
                continue
            seen.add(d.dunder_name)
            out.append(
                {
                    "name": d.dunder_name,
                    "type": str(d.type.value),
                    "description": " ".join((d.description or "").split()),
                }
            )
        time_grains = ["day", "week", "month", "quarter", "year"]
        out += [{"name": f"metric_time__{g}", "type": "time", "description": f"Metric time by {g}"} for g in time_grains]
        return sorted(out, key=lambda d: d["name"])

    def dimension_values(self, metrics: list[str], dimension: str) -> list[str]:
        with contextlib.redirect_stdout(sys.stderr):
            return self._engine.get_dimension_values(metric_names=metrics, get_group_by_values=dimension)

    # ---- querying ----
    def _request(self, metrics, group_by, where, order_by, limit):
        from metricflow.engine.metricflow_engine import MetricFlowQueryRequest

        wheres = [check_filter(w) for w in (where or [])]
        return MetricFlowQueryRequest.create(
            metric_names=list(metrics),
            group_by_names=list(group_by or []),
            where_constraints=wheres or None,
            order_by_names=list(order_by or []) or None,
            limit=min(int(limit or MAX_ROWS), MAX_ROWS),
        )

    def query(
        self,
        metrics: list[str],
        group_by: list[str] | None = None,
        where: list[str] | None = None,
        order_by: list[str] | None = None,
        limit: int | None = 100,
    ) -> dict:
        req = self._request(metrics, group_by, where, order_by, limit)
        with contextlib.redirect_stdout(sys.stderr):
            result = self._engine.query(req)
        table = result.result_df
        columns = list(table.column_names) if table is not None else []
        rows = [[_cell(v) for v in r] for r in table.rows] if table is not None else []
        return {"columns": columns, "rows": rows, "row_count": len(rows), "sql": result.sql}

    def explain(
        self,
        metrics: list[str],
        group_by: list[str] | None = None,
        where: list[str] | None = None,
        order_by: list[str] | None = None,
        limit: int | None = 100,
    ) -> str:
        req = self._request(metrics, group_by, where, order_by, limit)
        with contextlib.redirect_stdout(sys.stderr):
            return self._engine.explain(req).sql_statement.sql
