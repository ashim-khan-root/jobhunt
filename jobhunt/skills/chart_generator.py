"""Chart and visualization generation for dashboards."""

import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
REPORTS_DIR = BASE / "data" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_funnel_chart(stats: dict) -> str:
    try:
        import plotly.graph_objects as go

        stages = ["Jobs Scanned", "Evaluated", "Applied", "Interviews", "Offers"]
        values = [
            stats.get("total_jobs", 0),
            stats.get("evaluated_jobs", 0),
            stats.get("applications", 0),
            stats.get("interviews", 0),
            stats.get("offers", 0)
        ]

        fig = go.Figure(go.Funnel(
            y=stages, x=values,
            textinfo="value+percent initial",
            marker={"color": ["#3498db", "#2ecc71", "#f39c12", "#e74c3c", "#9b59b6"]}
        ))
        fig.update_layout(title="Job Application Funnel", width=700, height=400)

        chart_path = REPORTS_DIR / "funnel_chart.html"
        fig.write_html(str(chart_path))
        return str(chart_path)
    except ImportError:
        return "plotly not installed — skipping chart"


def generate_score_distribution(evaluations: list) -> str:
    try:
        import plotly.graph_objects as go

        scores = [e.get("composite_score", 0) for e in evaluations]
        fig = go.Figure(data=[go.Histogram(x=scores, nbinsx=10, marker_color="#3498db")])
        fig.update_layout(title="Job Match Score Distribution", xaxis_title="Score", yaxis_title="Count")

        chart_path = REPORTS_DIR / "score_distribution.html"
        fig.write_html(str(chart_path))
        return str(chart_path)
    except ImportError:
        return "plotly not installed — skipping chart"


def generate_stats_summary_text(stats: dict) -> str:
    lines = [
        "=== Job Hunt Stats ===",
        f"Jobs Scanned:     {stats.get('total_jobs', 0)}",
        f"Evaluated:        {stats.get('evaluated_jobs', 0)}",
        f"Applications:     {stats.get('applications', 0)}",
        f"Submitted:        {stats.get('submitted', 0)}",
        f"Interviews:       {stats.get('interviews', 0)}",
        f"Offers:           {stats.get('offers', 0)}",
        f"Rejected:         {stats.get('rejected', 0)}",
        f"Avg Match Score:  {stats.get('avg_score', 0):.1f}/10",
    ]
    if stats.get('submitted', 0) > 0:
        rate = stats.get('interviews', 0) / stats['submitted'] * 100
        lines.append(f"Response Rate:    {rate:.0f}%")
    return "\n".join(lines)
