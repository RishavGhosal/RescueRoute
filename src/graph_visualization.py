from __future__ import annotations

from typing import Any


NODE_STYLES = {
    "supply_hub": ("box", "#1f77b4", "#e8f2fb"),
    "supply_cache": ("box", "#1f77b4", "#e8f2fb"),
    "shelter": ("house", "#2ca02c", "#eaf7ea"),
    "medical": ("ellipse", "#d62728", "#fdecec"),
    "command_post": ("ellipse", "#9467bd", "#f2ecfa"),
    "utility": ("diamond", "#8c564b", "#f4eeee"),
    "road_node": ("circle", "#7f7f7f", "#f2f2f2"),
}

STATUS_COLORS = {
    "open": "#4d8f3a",
    "uncertain": "#c28f00",
    "hazardous": "#d95f02",
    "impassable": "#b00020",
}


def build_route_network_dot(
    road_network: dict[str, Any],
    selected_route: list[str] | None = None,
    ranked_routes: list[Any] | None = None,
) -> str:
    selected_edges = _path_edges(selected_route or [])
    alternate_edges: set[tuple[str, str]] = set()
    for route in ranked_routes or []:
        path = route.path if hasattr(route, "path") else route.get("path", [])
        alternate_edges.update(_path_edges(path))

    lines = [
        "graph RescueRoute {",
        "  graph [rankdir=LR, bgcolor=\"transparent\", splines=true, overlap=false];",
        "  node [fontname=\"Arial\", fontsize=10, margin=0.08];",
        "  edge [fontname=\"Arial\", fontsize=9];",
    ]

    locations = road_network.get("locations", {})
    for node in road_network["nodes"]:
        meta = locations.get(node, {})
        shape, color, fill = NODE_STYLES.get(meta.get("type", "road_node"), NODE_STYLES["road_node"])
        risk = meta.get("risk_score")
        risk_label = f"\\nrisk {float(risk):.2f}" if isinstance(risk, (int, float)) else ""
        lines.append(
            f'  "{_escape(node)}" [label="{_escape(node)}{risk_label}", shape={shape}, '
            f'style="filled", color="{color}", fillcolor="{fill}"];'
        )

    for edge in road_network["edges"]:
        key = _edge_key(edge["from"], edge["to"])
        status = edge["status"]
        color = STATUS_COLORS.get(status, "#555555")
        width = "3.0" if key in selected_edges else ("2.0" if key in alternate_edges else "1.2")
        style = "bold" if key in selected_edges else ("dashed" if status in {"uncertain", "hazardous"} else "solid")
        label_parts = [edge["road_id"], f'{float(edge["distance"]):g} mi', status]
        if edge.get("hazard_type"):
            label_parts.append(edge["hazard_type"])
        label = "\\n".join(_escape(part) for part in label_parts if part)
        lines.append(
            f'  "{_escape(edge["from"])}" -- "{_escape(edge["to"])}" '
            f'[label="{label}", color="{color}", penwidth={width}, style="{style}"];'
        )

    lines.append("}")
    return "\n".join(lines)


def _path_edges(path: list[str]) -> set[tuple[str, str]]:
    return {_edge_key(left, right) for left, right in zip(path, path[1:])}


def _edge_key(left: str, right: str) -> tuple[str, str]:
    return tuple(sorted((left, right)))


def _escape(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"')
