"""
title: MCP Dashboards – Rich UI Charts
author: mcp-dashboards
version: 1.0.0
description: >
  Renders interactive charts, dashboards, and tables as Rich UI embeds
  powered by the MCP Dashboards HTTP server.

  Start the server first:
    npx mcp-dashboards          # listens on http://localhost:3001
  Then configure the Valve below with that URL.

required_open_webui_version: 0.4.0
"""

import json
import requests
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field


def _error_html(message: str) -> HTMLResponse:
    """Return a styled error card so the user sees a clear message in the embed."""
    html = f"""<!DOCTYPE html>
<html><head><style>
  body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
       margin:0;padding:20px;background:#fff1f0;color:#5c0011;}}
  h3{{margin:0 0 8px;font-size:1em;}}
  pre{{background:#ffe;border:1px solid #fbb;padding:8px;border-radius:4px;
       font-size:.85em;white-space:pre-wrap;}}
  p{{margin:8px 0 0;font-size:.85em;opacity:.8;}}
</style></head><body>
  <h3>⚠ MCP Dashboards – Render Error</h3>
  <pre>{message}</pre>
  <p>Make sure the server is running: <code>npx mcp-dashboards</code></p>
  <script>
    parent.postMessage({{type:'iframe:height',height:document.documentElement.scrollHeight}},'*');
  </script>
</body></html>"""
    return HTMLResponse(content=html, headers={"Content-Disposition": "inline"})


class Tools:
    class Valves(BaseModel):
        server_url: str = Field(
            default="http://host.docker.internal:3001",
            description=(
                "Base URL of the running MCP Dashboards HTTP server "
                "(npx mcp-dashboards). "
                "Open WebUI runs in Docker, so use host.docker.internal to reach "
                "your host machine. On Linux you may need to start Open WebUI with "
                "--add-host=host.docker.internal:host-gateway. "
                "Use http://localhost:3001 only when Open WebUI is NOT in Docker."
            ),
        )

    def __init__(self):
        self.valves = self.Valves()

    # ------------------------------------------------------------------
    # Internal helper
    # ------------------------------------------------------------------

    def _render(self, chart_data: dict) -> tuple:
        """POST chart JSON to /render and return (HTMLResponse, context) tuple."""
        try:
            url = self.valves.server_url.rstrip("/") + "/render"
            resp = requests.post(url, json=chart_data, timeout=20)
            resp.raise_for_status()
            ctx = {"status": "ok", "type": chart_data.get("type"), "title": chart_data.get("title")}
            return HTMLResponse(content=resp.text, headers={"Content-Disposition": "inline"}), ctx
        except Exception as exc:
            return _error_html(str(exc)), {"status": "error", "message": str(exc)}

    # ------------------------------------------------------------------
    # Chart tools
    # ------------------------------------------------------------------

    def render_bar_chart(
        self,
        title: str,
        labels_json: str,
        datasets_json: str,
        horizontal: bool = False,
        stacked: bool = False,
        theme: str = "",
    ) -> tuple:
        """
        Render an interactive bar chart as a Rich UI embed.

        :param title: Chart title
        :param labels_json: JSON array of category labels, e.g. '["Q1","Q2","Q3","Q4"]'
        :param datasets_json: JSON array of series, e.g. '[{"label":"Revenue","data":[10,20,30,40]}]'
        :param horizontal: Use horizontal bars instead of vertical
        :param stacked: Stack datasets on top of each other
        :param theme: Theme preset: boardroom, corporate, startup, tokyo-midnight, etc.
        """
        data: dict = {
            "type": "bar",
            "title": title,
            "labels": json.loads(labels_json),
            "datasets": json.loads(datasets_json),
            "options": {"horizontal": horizontal, "stacked": stacked},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_line_chart(
        self,
        title: str,
        labels_json: str,
        datasets_json: str,
        fill: bool = True,
        smooth: bool = True,
        theme: str = "",
    ) -> tuple:
        """
        Render an interactive line or area chart as a Rich UI embed.

        :param title: Chart title
        :param labels_json: JSON array of x-axis labels, e.g. '["Jan","Feb","Mar"]'
        :param datasets_json: JSON array of series, e.g. '[{"label":"Users","data":[10,25,18]}]'
        :param fill: Fill area under the line
        :param smooth: Use smooth curve interpolation
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "line",
            "title": title,
            "labels": json.loads(labels_json),
            "datasets": json.loads(datasets_json),
            "options": {"fill": fill, "smooth": smooth},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_pie_chart(
        self,
        title: str,
        data_json: str,
        donut: bool = False,
        theme: str = "",
    ) -> tuple:
        """
        Render an interactive pie or donut chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value} pairs, e.g. '[{"label":"A","value":40}]'
        :param donut: Render as a donut chart with a hollow centre
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "pie",
            "title": title,
            "data": json.loads(data_json),
            "options": {"donut": donut},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_scatter_chart(
        self,
        title: str,
        datasets_json: str,
        x_label: str = "",
        y_label: str = "",
        show_line: bool = False,
        theme: str = "",
    ) -> tuple:
        """
        Render an interactive scatter plot as a Rich UI embed.

        :param title: Chart title
        :param datasets_json: JSON array of series with x,y points, e.g. '[{"label":"A","data":[{"x":1,"y":2}]}]'
        :param x_label: Label for the x-axis
        :param y_label: Label for the y-axis
        :param show_line: Connect points with lines
        :param theme: Theme preset name
        """
        opts: dict = {"showLine": show_line}
        if x_label:
            opts["xLabel"] = x_label
        if y_label:
            opts["yLabel"] = y_label
        data: dict = {
            "type": "scatter",
            "title": title,
            "datasets": json.loads(datasets_json),
            "options": opts,
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_table(
        self,
        title: str,
        columns_json: str,
        rows_json: str,
        striped: bool = False,
        theme: str = "",
    ) -> tuple:
        """
        Render a sortable interactive data table as a Rich UI embed.

        :param title: Table title
        :param columns_json: JSON array of column names, e.g. '["Name","Value","Change"]'
        :param rows_json: JSON array of row objects whose keys match the column names
        :param striped: Alternating row colours
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "table",
            "title": title,
            "columns": json.loads(columns_json),
            "rows": json.loads(rows_json),
            "options": {"striped": striped},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_dashboard(
        self,
        title: str,
        charts_json: str,
        kpis_json: str = "[]",
        columns: int = 0,
        theme: str = "",
    ) -> tuple:
        """
        Render a full dashboard with KPI cards and multiple charts in a responsive grid.

        :param title: Dashboard title
        :param charts_json: JSON array of chart configs. Each must have a 'type' and matching data fields.
          Example: '[{"type":"bar","title":"Revenue","labels":["Q1","Q2"],"datasets":[{"label":"Sales","data":[10,20]}]}]'
        :param kpis_json: JSON array of KPI cards, e.g. '[{"label":"Revenue","value":"$1.2M","change":12}]'
        :param columns: Grid columns 1-4 (0 = auto)
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "dashboard",
            "title": title,
            "charts": json.loads(charts_json),
            "kpis": json.loads(kpis_json),
        }
        if columns:
            payload["columns"] = columns
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_from_json(
        self,
        title: str,
        data_json: str,
        preferred_type: str = "",
    ) -> tuple:
        """
        Automatically detect the best chart type for any JSON data and render it as a Rich UI embed.

        :param title: Chart title
        :param data_json: Any JSON — arrays, objects, key-value pairs, nested structures
        :param preferred_type: Force a specific type: pie, bar, line, scatter, or table
        """
        opts: dict = {}
        if preferred_type:
            opts["preferredType"] = preferred_type
        payload: dict = {
            "type": "auto",
            "title": title,
            "data": json.loads(data_json),
            "options": opts,
        }
        return self._render(payload)
