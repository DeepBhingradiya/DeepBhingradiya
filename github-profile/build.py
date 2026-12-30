"""Generates light and dark Semantic Knowledge Graph SVGs for the GitHub profile."""
import html
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent / "assets"
FONT = "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "node": "#161b22",
        "subnode": "#0f141b",
        "accent_bg": "#111d2e",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "line": "#30363d",
        "rings": ["#58a6ff", "#3fb950", "#39c5cf", "#8b949e", "#d29922", "#a371f7"],
    },
    "light": {
        "bg": "#ffffff",
        "node": "#f6f8fa",
        "subnode": "#eef2f6",
        "accent_bg": "#eef5ff",
        "text": "#1f2328",
        "muted": "#57606a",
        "line": "#d0d7de",
        "rings": ["#0969da", "#1a7f37", "#0e7490", "#57606a", "#9a6700", "#8250df"],
    },
}


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def text(x, y, s, fill, size=12, anchor="middle", weight=400, letter_spacing=None, family=FONT):
    ls = f' letter-spacing="{letter_spacing}"' if letter_spacing is not None else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{esc(fill)}" font-family="{esc(family)}" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}"{ls}>{esc(s)}</text>'
    )


def svg(w, h, title, body, t):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="{esc(FONT)}" role="img">'
        f"<title>{esc(title)}</title>"
        f'<rect width="{w}" height="{h}" rx="12" fill="{esc(t["bg"])}"/>{body}</svg>'
    )


def boundary_point(node, tx, ty):
    """Intersection point on a node's rectangle or circle boundary toward (tx, ty)."""
    cx, cy = node["x"], node["y"]
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    if node["shape"] == "circle":
        dist = math.hypot(dx, dy)
        r = node["r"] + 2
        return cx + dx / dist * r, cy + dy / dist * r
    hw, hh = node["w"] / 2 + 2, node["h"] / 2 + 2
    scale_x = abs(dx) / hw if dx else 0
    scale_y = abs(dy) / hh if dy else 0
    scale = max(scale_x, scale_y) or 1
    return cx + dx / scale, cy + dy / scale


def curved_edge(src, dst, curve, color, label=None, t=None, directed=True):
    """Draws a quadratic Bezier property-graph edge with monospace relationship type."""
    sx, sy = boundary_point(src, dst["x"], dst["y"])
    ex, ey = boundary_point(dst, src["x"], src["y"])
    mx, my = (sx + ex) / 2, (sy + ey) / 2
    dx, dy = ex - sx, ey - sy
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length, dx / length
    qx, qy = mx + nx * curve, my + ny * curve

    marker = ' marker-end="url(#arr)"' if directed else ""
    path = (
        f'<path class="e" d="M {sx:.1f} {sy:.1f} Q {qx:.1f} {qy:.1f} {ex:.1f} {ey:.1f}" '
        f'stroke="{color}" stroke-width="1.4" stroke-opacity="0.85" fill="none"{marker}/>'
    )
    badge = ""
    if label and t:
        lx = 0.25 * sx + 0.5 * qx + 0.25 * ex
        ly = 0.25 * sy + 0.5 * qy + 0.25 * ey
        tag = f":{label}"
        pad_w = max(48, len(tag) * 5.7 + 12)
        badge = (
            f'<rect x="{lx - pad_w / 2:.1f}" y="{ly - 8:.1f}" width="{pad_w:.1f}" height="16" '
            f'rx="4" fill="{t["bg"]}" stroke="{t["line"]}" stroke-width="0.7"/>'
            + text(lx, ly + 3.0, tag, t["muted"], 8.5, "middle", 600, family=MONO)
        )
    return path, badge


def draw_node(n, t):
    ring = t["rings"][n["ring"]]
    tip = f'{n["title"]} — {n["sub"]}' if n.get("sub") else n["title"]
    out = f"<g><title>{esc(tip)}</title>"
    if n["shape"] == "circle":
        if n.get("halo"):
            out += (
                f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"] + 34}" fill="url(#coreGlow)"/>'
                f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"] + 7}" '
                f'fill="none" stroke="{ring}" stroke-width="1" stroke-opacity="0.35" stroke-dasharray="3 3"/>'
            )
        out += (
            f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]}" '
            f'fill="{t[n.get("fill", "accent_bg")]}" stroke="{ring}" stroke-width="2.4"/>'
        )
        if n.get("lines"):
            out += text(n["x"], n["y"] - 14, n["lines"][0], t["text"], 14.5, "middle", 700)
            out += text(n["x"], n["y"] + 4, n["lines"][1], t["text"], 12.5, "middle", 600)
            out += text(n["x"], n["y"] + 21, n["sub"], ring, 9.5, "middle", 600, family=MONO)
        else:
            out += text(n["x"], n["y"] - 5, n["title"], t["text"], 15.5, "middle", 700)
            out += text(n["x"], n["y"] + 13, n["sub"], ring, 10, "middle", 600, family=MONO)
        return out + "</g>"

    rx = n.get("rx", 12)
    out += (
        f'<rect x="{n["x"] - n["w"] / 2:.1f}" y="{n["y"] - n["h"] / 2:.1f}" '
        f'width="{n["w"]}" height="{n["h"]}" rx="{rx}" '
        f'fill="{t[n.get("fill", "node")]}" stroke="{ring}" stroke-width="1.6"/>'
    )
    if n.get("sub"):
        out += text(n["x"], n["y"] - 4, n["title"], t["text"], 11, "middle", 600)
        out += text(n["x"], n["y"] + 11.5, n["sub"], t["muted"], 9.2, "middle", 500)
    else:
        out += text(n["x"], n["y"] + 4, n["title"], t["text"], 11, "middle", 600)
    return out + "</g>"


def graph(t):
    w, h = 1060, 540
    b = (
        "<defs>"
        f'<marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        f'<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{t["muted"]}" opacity="0.85"/>'
        "</marker>"
        f'<radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">'
        f'<stop offset="0%" stop-color="{t["rings"][0]}" stop-opacity="0.22"/>'
        f'<stop offset="100%" stop-color="{t["rings"][0]}" stop-opacity="0"/>'
        "</radialGradient>"
        f'<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<circle cx="12" cy="12" r="0.9" fill="{t["line"]}" opacity="0.55"/>'
        "</pattern>"
        "</defs>"
        "<style>"
        ".e{stroke-dasharray:5 5;animation:f 3s linear infinite}"
        "@keyframes f{to{stroke-dashoffset:-20}}"
        "@media(prefers-reduced-motion:reduce){.e{animation:none}}"
        "</style>"
        f'<rect width="{w}" height="{h}" rx="12" fill="url(#dots)"/>'
    )

    b += text(26, 32, 'MATCH (r:AIEngineer {name: "Deep Bhingradiya"})-[rel]->(n)', t["text"], 12.5, "start", 600, family=MONO)

    legend = [
        ("AIEngineer", 0),
        ("GraphRAG", 5),
        ("KG & Stack", 2),
        ("Experience", 1),
        ("Venture", 4),
        ("Education", 3),
    ]
    lx = 1034
    for lbl, r_idx in reversed(legend):
        tw = len(lbl) * 6.0 + 18
        lx -= tw
        b += f'<circle cx="{lx + 6:.1f}" cy="28" r="4.5" fill="{t["rings"][r_idx]}"/>'
        b += text(lx + 15, 31.5, lbl, t["muted"], 9.5, "start", 500, family=MONO)
        lx -= 6

    nodes = {
        "deep": {"shape": "circle", "x": 430, "y": 285, "r": 54, "halo": True, "title": "Deep Bhingradiya", "lines": ["Deep", "Bhingradiya"], "sub": "AI Engineer", "ring": 0},
        "thesis": {"shape": "rect", "x": 155, "y": 95, "w": 216, "h": 48, "title": "B. Braun Group", "sub": "AI Engineer · Master's Thesis", "ring": 1},
        "intern": {"shape": "rect", "x": 135, "y": 205, "w": 216, "h": 48, "title": "B. Braun Group", "sub": "Software Project Mgmt · Intern", "ring": 1},
        "startup": {"shape": "rect", "x": 135, "y": 335, "w": 216, "h": 48, "title": "Triclone Technologies", "sub": "Founder & CEO · Jul 2020 – Aug 2024", "ring": 4},
        "msc": {"shape": "rect", "x": 180, "y": 465, "w": 208, "h": 46, "title": "Heilbronn University", "sub": "M.Sc. Software Engineering", "ring": 3},
        "btech": {"shape": "rect", "x": 430, "y": 478, "w": 200, "h": 46, "title": "P P Savani University", "sub": "B.Tech. Computer Science", "ring": 3},
        "sys1": {"shape": "rect", "x": 460, "y": 95, "w": 252, "h": 50, "title": "Hybrid Graph-Vector RAG", "sub": "39,056 Nodes · 82,873 Rels · +85.1% Recall", "ring": 5, "fill": "subnode"},
        "sys2": {"shape": "rect", "x": 850, "y": 95, "w": 236, "h": 50, "title": "Ontology-Driven GraphRAG", "sub": "-86% Hallucination · >95% Citations", "ring": 5, "fill": "subnode"},
        "kg": {"shape": "rect", "x": 735, "y": 235, "w": 264, "h": 48, "rx": 24, "title": "Graph Engines & Stores", "sub": "Neo4j · Cypher · Stardog · Fluree · TopQuadrant", "ring": 2, "fill": "subnode"},
        "sem": {"shape": "rect", "x": 918, "y": 345, "w": 236, "h": 46, "rx": 23, "title": "Semantic Web & Ontologies", "sub": "RDF · OWL · RDFS · SHACL · SPARQL", "ring": 2, "fill": "subnode"},
        "rag": {"shape": "rect", "x": 755, "y": 460, "w": 292, "h": 48, "rx": 24, "title": "Hybrid Retrieval & LLM Ops", "sub": "Azure AI Search · Azure OpenAI · LangChain · RAGAS", "ring": 2, "fill": "subnode"},
    }

    edges = [
        ("deep", "thesis", 24, "RESEARCHING_AT", 1, True),
        ("deep", "intern", -14, "INTERNED_AT", 1, True),
        ("deep", "startup", 14, "FOUNDED", 4, True),
        ("deep", "msc", 14, "PURSUING", 3, True),
        ("deep", "btech", 0, "ALUMNUS_OF", 3, True),
        ("deep", "sys1", 0, "ARCHITECTED", 5, True),
        ("sys1", "sys2", 0, "COMPLEMENTS", 5, False),
        ("deep", "kg", -14, "GRAPH_ENGINES", 2, True),
        ("deep", "rag", 18, "BUILDS_WITH", 2, True),
        ("sys1", "kg", -14, "GRAPH_STORE", 2, True),
        ("sys2", "kg", 10, "QUERIES", 2, True),
        ("sys2", "sem", -34, "MODELED_IN", 2, True),
        ("kg", "sem", -14, "SEMANTICS", 2, True),
        ("kg", "rag", 22, "RRF_FUSION", 2, True),
        ("sem", "rag", 10, "GROUNDS", 2, True),
    ]

    paths, badges = [], []
    for edge in edges:
        src_k, dst_k, curve, label, r_idx = edge[:5]
        directed = edge[5] if len(edge) > 5 else True
        p, bg = curved_edge(nodes[src_k], nodes[dst_k], curve, t["rings"][r_idx], label, t, directed=directed)
        paths.append(p)
        badges.append(bg)

    b += "".join(paths)
    b += "".join(badges)
    for n in nodes.values():
        b += draw_node(n, t)

    title = (
        "Knowledge graph centered on Deep (AI Engineer), connected to Master's Thesis and Internship at "
        "B. Braun Group, Founder & CEO at Triclone Technologies Private Limited (Jul 2020 - Aug 2024), Heilbronn "
        "University of Applied Sciences, P P Savani University, Hybrid Graph-Vector RAG, Ontology-Driven "
        "GraphRAG, Neo4j, Cypher, Stardog, Fluree, TopQuadrant, RDF, OWL, RDFS, SHACL, SPARQL, Azure AI Search, "
        "Azure OpenAI, LangChain, and RAGAS."
    )
    return svg(w, h, title, b, t)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        (OUT / f"knowledge-graph-{name}.svg").write_text(graph(t), encoding="utf-8")
