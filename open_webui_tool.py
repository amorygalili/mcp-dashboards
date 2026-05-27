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

    def render_candlestick_chart(
        self,
        title: str,
        data_json: str,
        chart_type: str = "candlestick",
        show_volume: bool = False,
        theme: str = "",
    ) -> tuple:
        """
        Render a candlestick or OHLC financial chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {date, o, h, l, c, v?} OHLC data points, e.g. '[{"date":"2024-01-01","o":100,"h":110,"l":95,"c":105}]'
        :param chart_type: Chart style: 'candlestick' (default) or 'ohlc'
        :param show_volume: Show volume bars below chart
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "candlestick",
            "title": title,
            "data": json.loads(data_json),
            "options": {"type": chart_type, "showVolume": show_volume},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_radar_chart(
        self,
        title: str,
        labels_json: str,
        datasets_json: str,
        fill: bool = True,
        theme: str = "",
    ) -> tuple:
        """
        Render a radar (spider/web) chart as a Rich UI embed.

        :param title: Chart title
        :param labels_json: JSON array of axis labels, e.g. '["Speed","Power","Range","Durability"]'
        :param datasets_json: JSON array of series, e.g. '[{"label":"Product A","data":[80,65,90,50]}]'
        :param fill: Fill the area inside the radar polygon
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "radar",
            "title": title,
            "labels": json.loads(labels_json),
            "datasets": json.loads(datasets_json),
            "options": {"fill": fill},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_treemap_chart(
        self,
        title: str,
        data_json: str,
        theme: str = "",
    ) -> tuple:
        """
        Render a treemap chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value, group?} items, e.g. '[{"label":"Tech","value":40},{"label":"Health","value":25}]'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "treemap",
            "title": title,
            "data": json.loads(data_json),
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_sankey_chart(
        self,
        title: str,
        data_json: str,
        theme: str = "",
    ) -> tuple:
        """
        Render a Sankey flow diagram as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {from, to, flow} flows, e.g. '[{"from":"Budget","to":"Marketing","flow":30}]'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "sankey",
            "title": title,
            "data": json.loads(data_json),
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_wordcloud_chart(
        self,
        title: str,
        data_json: str,
        theme: str = "",
    ) -> tuple:
        """
        Render a word cloud as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {text, value} words, e.g. '[{"text":"AI","value":90},{"text":"Cloud","value":70}]'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "wordcloud",
            "title": title,
            "data": json.loads(data_json),
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_boxplot_chart(
        self,
        title: str,
        labels_json: str,
        datasets_json: str,
        style: str = "boxplot",
        theme: str = "",
    ) -> tuple:
        """
        Render a boxplot or violin chart as a Rich UI embed.

        :param title: Chart title
        :param labels_json: JSON array of category labels, e.g. '["Q1","Q2","Q3"]'
        :param datasets_json: JSON array of series where each data item is an array of raw values, e.g. '[{"label":"Group A","data":[[2,5,7,8,12,15,18]]}]'
        :param style: Visualization style: 'boxplot' (default) or 'violin'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "boxplot",
            "title": title,
            "labels": json.loads(labels_json),
            "datasets": json.loads(datasets_json),
            "options": {"style": style},
        }
        if theme:
            data["theme"] = theme
        return self._render(data)


    def render_bullet_chart(
        self,
        title: str,
        data_json: str,
        zone_labels_json: str = "[]",
        zone_colors_json: str = "[]",
        theme: str = "",
    ) -> tuple:
        """
        Render a bullet chart (KPI vs target) as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, actual, target, zones?, unit?, subtitle?, tooltip?}, e.g. '[{"label":"Revenue","actual":275,"target":300,"zones":[150,225,300]}]'
        :param zone_labels_json: JSON array of zone band labels, e.g. '["Poor","OK","Good"]'
        :param zone_colors_json: JSON array of zone band colors, e.g. '["#e74c3c","#f39c12","#2ecc71"]'
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "bullet",
            "title": title,
            "data": json.loads(data_json),
        }
        zone_labels = json.loads(zone_labels_json)
        zone_colors = json.loads(zone_colors_json)
        if zone_labels:
            payload["zoneLabels"] = zone_labels
        if zone_colors:
            payload["zoneColors"] = zone_colors
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_lollipop_chart(
        self,
        title: str,
        data_json: str,
        theme: str = "",
    ) -> tuple:
        """
        Render a lollipop chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value, color?, target?, tooltip?} items, e.g. '[{"label":"Alpha","value":85},{"label":"Beta","value":62}]'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "lollipop",
            "title": title,
            "data": json.loads(data_json),
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_dumbbell_chart(
        self,
        title: str,
        data_json: str,
        before_label: str = "",
        after_label: str = "",
        unit: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a dumbbell (before/after gap) chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, before, after, tooltip?} items, e.g. '[{"label":"Q1","before":20,"after":45}]'
        :param before_label: Label for the 'before' column (default: Before)
        :param after_label: Label for the 'after' column (default: After)
        :param unit: Unit suffix appended to values
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "dumbbell",
            "title": title,
            "data": json.loads(data_json),
        }
        if before_label:
            payload["beforeLabel"] = before_label
        if after_label:
            payload["afterLabel"] = after_label
        if unit:
            payload["unit"] = unit
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_variance_chart(
        self,
        title: str,
        data_json: str,
        unit: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a variance (actual vs budget) chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, budget, actual} items, e.g. '[{"label":"Jan","budget":90,"actual":100}]'
        :param unit: Unit suffix (e.g. '$', 'k')
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "variance",
            "title": title,
            "data": json.loads(data_json),
        }
        if unit:
            payload["unit"] = unit
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_funnel_chart(
        self,
        title: str,
        data_json: str,
        show_conversion: bool = True,
        theme: str = "",
    ) -> tuple:
        """
        Render a funnel (conversion) chart as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value, color?} stages top-to-bottom, e.g. '[{"label":"Visitors","value":1000},{"label":"Leads","value":600}]'
        :param show_conversion: Show conversion percentage between stages
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "funnel",
            "title": title,
            "data": json.loads(data_json),
            "showConversion": show_conversion,
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_slope_chart(
        self,
        title: str,
        data_json: str,
        period_start: str = "",
        period_end: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a slope chart (ranking change between two periods) as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, start, end, color?} items, e.g. '[{"label":"Product A","start":30,"end":55}]'
        :param period_start: Label for the start period (e.g. '2024')
        :param period_end: Label for the end period (e.g. '2025')
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "slope",
            "title": title,
            "data": json.loads(data_json),
        }
        if period_start:
            payload["periodStart"] = period_start
        if period_end:
            payload["periodEnd"] = period_end
        if theme:
            payload["theme"] = theme
        return self._render(payload)


    def render_waffle_chart(
        self,
        title: str,
        data_json: str,
        theme: str = "",
    ) -> tuple:
        """
        Render a waffle chart (10×10 proportion grid) as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value, color?} composition items (values should sum to ~100), e.g. '[{"label":"Complete","value":73},{"label":"Remaining","value":27}]'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "waffle",
            "title": title,
            "data": json.loads(data_json),
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_sparkline_chart(
        self,
        title: str,
        data_json: str,
        theme: str = "",
    ) -> tuple:
        """
        Render a sparkline card grid as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value, change?, sparkline[], good?} cards, e.g. '[{"label":"Revenue","value":"$1.2M","change":"+12%","sparkline":[10,15,12,18,20]}]'
        :param theme: Theme preset name
        """
        data: dict = {
            "type": "sparkline",
            "title": title,
            "data": json.loads(data_json),
        }
        if theme:
            data["theme"] = theme
        return self._render(data)

    def render_radial_cluster(
        self,
        title: str,
        metrics_json: str,
        alert: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a radial cluster (multi-metric ring gauges) as a Rich UI embed.

        :param title: Chart title
        :param metrics_json: JSON array of {label, value, status?} ring metrics (value 0-100), e.g. '[{"label":"Uptime","value":95,"status":"good"},{"label":"Latency","value":60,"status":"warn"}]'
        :param alert: Optional alert message displayed below the rings
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "radial_cluster",
            "title": title,
            "metrics": json.loads(metrics_json),
        }
        if alert:
            payload["alert"] = alert
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_waterfall_chart(
        self,
        title: str,
        data_json: str,
        unit: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a waterfall chart (cumulative impact) as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, value, type?} items. type is 'total', 'add', or 'sub' (auto-inferred if omitted), e.g. '[{"label":"Start","value":100},{"label":"Sales","value":50},{"label":"Costs","value":-30},{"label":"End","value":120,"type":"total"}]'
        :param unit: Unit suffix (e.g. '$', 'k')
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "waterfall",
            "title": title,
            "data": json.loads(data_json),
        }
        if unit:
            payload["unit"] = unit
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_heatmap_chart(
        self,
        title: str,
        rows_json: str,
        columns_json: str,
        values_json: str,
        color_scale: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a heatmap (2D intensity grid) as a Rich UI embed.

        :param title: Chart title
        :param rows_json: JSON array of row labels, e.g. '["Mon","Tue","Wed"]'
        :param columns_json: JSON array of column labels, e.g. '["9am","12pm","3pm"]'
        :param values_json: JSON 2D array of numeric values [row][column], e.g. '[[3,7,5],[8,4,6],[1,5,8]]'
        :param color_scale: Color scale: 'default', 'red-green', 'blue', or 'heat'
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "heatmap",
            "title": title,
            "rows": json.loads(rows_json),
            "columns": json.loads(columns_json),
            "values": json.loads(values_json),
        }
        if color_scale:
            payload["colorScale"] = color_scale
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_geo_chart(
        self,
        title: str,
        data_json: str,
        projection: str = "",
        color_scale: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a choropleth world map as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON object of {alpha2CountryCode: value} pairs using ISO 3166-1 alpha-2 codes, e.g. '{"US":100,"DE":50,"IN":75}'
        :param projection: Map projection: 'naturalEarth1' (default), 'equalEarth', or 'mercator'
        :param color_scale: Color scale: 'blue' (default), 'green', 'red', 'heat', 'purple', 'orange'
        :param theme: Theme preset name
        """
        opts: dict = {}
        if projection:
            opts["projection"] = projection
        if color_scale:
            opts["colorScale"] = color_scale
        payload: dict = {
            "type": "geo",
            "title": title,
            "data": json.loads(data_json),
            "options": opts,
        }
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_bubble_map(
        self,
        title: str,
        data_json: str,
        projection: str = "",
        bubble_color: str = "",
        theme: str = "",
    ) -> tuple:
        """
        Render a bubble map (sized circles at geographic coordinates) as a Rich UI embed.

        :param title: Chart title
        :param data_json: JSON array of {label, latitude, longitude, value} points, e.g. '[{"label":"New York","latitude":40.7,"longitude":-74.0,"value":500}]'
        :param projection: Map projection: 'naturalEarth1' (default), 'equalEarth', or 'mercator'
        :param bubble_color: Bubble fill color as hex (e.g. '#e74c3c'). Defaults to theme accent
        :param theme: Theme preset name
        """
        opts: dict = {}
        if projection:
            opts["projection"] = projection
        if bubble_color:
            opts["bubbleColor"] = bubble_color
        payload: dict = {
            "type": "bubble_map",
            "title": title,
            "data": json.loads(data_json),
            "options": opts,
        }
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_timeline_chart(
        self,
        title: str,
        milestones_json: str,
        subtitle: str = "",
        orientation: str = "vertical",
        theme: str = "",
    ) -> tuple:
        """
        Render a timeline (milestone tracker) as a Rich UI embed.

        :param title: Chart title
        :param milestones_json: JSON array of {label, status, date?} milestones. Status: 'done', 'active', 'pending', or 'blocked', e.g. '[{"label":"Research","status":"done","date":"Jan"},{"label":"Build","status":"active","date":"Mar"}]'
        :param subtitle: Optional subtitle text
        :param orientation: Layout direction: 'vertical' (default) or 'horizontal' (best for ≤8 items)
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "timeline",
            "title": title,
            "milestones": json.loads(milestones_json),
            "orientation": orientation,
        }
        if subtitle:
            payload["subtitle"] = subtitle
        if theme:
            payload["theme"] = theme
        return self._render(payload)

    def render_hero_metric(
        self,
        title: str,
        variant: str = "big_number",
        value: str = "",
        unit: str = "",
        label: str = "",
        change: float = 0.0,
        progress: float = 0.0,
        sparkline_json: str = "[]",
        extra_json: str = "{}",
        theme: str = "",
    ) -> tuple:
        """
        Render a hero metric widget as a Rich UI embed. Supports 11 variants.

        :param title: Widget title
        :param variant: Widget variant: 'big_number' (default), 'progress_ring', 'status', 'comparison', 'rank', 'countdown', 'threshold', 'breakdown', 'nps', 'orb', or 'gem'
        :param value: Main metric value (number or string)
        :param unit: Unit label (e.g. '%', 'USD', 'grams')
        :param label: Sub-label text
        :param change: Percentage change for big_number variant (positive = up)
        :param progress: Ring fill 0-100 for progress_ring variant
        :param sparkline_json: JSON array of numbers for mini bar sparkline, e.g. '[10,15,12,18,20]'
        :param extra_json: JSON object of additional variant-specific fields, e.g. '{"statusLevel":"good","subsystems":[{"name":"API","status":"good"}]}'
        :param theme: Theme preset name
        """
        payload: dict = {
            "type": "hero_metric",
            "title": title,
            "variant": variant,
        }
        if value:
            payload["value"] = value
        if unit:
            payload["unit"] = unit
        if label:
            payload["label"] = label
        if change:
            payload["change"] = change
        if progress:
            payload["progress"] = progress
        sparkline = json.loads(sparkline_json)
        if sparkline:
            payload["sparkline"] = sparkline
        extra = json.loads(extra_json)
        payload.update(extra)
        if theme:
            payload["theme"] = theme
        return self._render(payload)

