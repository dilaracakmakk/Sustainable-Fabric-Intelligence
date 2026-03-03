from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.calculator import compute_base_metrics, load_fiber_factors
from engine.scoring import compute_score


def _metric_card(title: str, value: str, subtitle: str = "", badge: str = "Decision Support"):
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #F9FBF8 0%, #FFFFFF 100%);
            border:1px solid #E6EFE6;
            border-radius:18px;
            padding:18px;
            box-shadow: 0 8px 24px rgba(30,70,30,0.06);
        ">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div style="font-size:14px;color:#445;">{title}</div>
                <div style="
                    font-size:12px;
                    padding:4px 10px;
                    border-radius:999px;
                    background:#EAF4EA;
                    color:#2E7D32;
                    border:1px solid #D6EAD6;
                ">{badge}</div>
            </div>
            <div style="font-size:40px;font-weight:800;line-height:1.1;color:#1B2A1B;margin-top:8px;">{value}</div>
            <div style="font-size:12px;color:#667;margin-top:6px;">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def _gauge(title: str, value: float, vmin: float, vmax: float):
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            title={"text": title},
            gauge={
                "axis": {"range": [vmin, vmax]},
                "bar": {"thickness": 0.25},
                "steps": [
                    {
                        "range": [vmin, vmin + (vmax - vmin) * 0.33],
                        "color": "#FDECEC"
                    },
                    {
                        "range": [
                            vmin + (vmax - vmin) * 0.33,
                            vmin + (vmax - vmin) * 0.66
                        ],
                        "color": "#FFF4E5"
                    },
                    {
                        "range": [vmin + (vmax - vmin) * 0.66, vmax],
                        "color": "#EAF6EA"
                    },
                ],
            },
        )
    )
    fig.update_layout(
        margin=dict(l=10, r=10, t=50, b=10),
        height=260
    )
    return fig


def run():
    st.set_page_config(page_title="Sustainable Fabric Intelligence", layout="wide")
    st.title("🌿 Sustainable Fabric Intelligence")
    st.caption("Decision-support tool (assumption-based). Not a certified LCA report.")

    fiber_df = load_fiber_factors(Path("data") / "fiber_factors.csv")
    process_df = pd.read_csv(Path("data") / "process_factors.csv").set_index("process")
    fiber_options = fiber_df["fiber"].tolist()

    with st.sidebar:
        st.header("Material Input")
        process = st.selectbox("Process Level", ["raw", "dyed", "finished"], index=1)

        st.markdown("### Fiber blend (%)")
        f1 = st.selectbox("Fiber 1", fiber_options, index=0)
        p1 = st.slider("Fiber 1 %", 0, 100, 60)

        f2 = st.selectbox("Fiber 2", fiber_options, index=min(2, len(fiber_options) - 1))
        p2 = st.slider("Fiber 2 %", 0, 100, 40)

        f3 = st.selectbox("Fiber 3 (optional)", ["(none)"] + fiber_options, index=0)
        p3 = 0
        if f3 != "(none)":
            p3 = st.slider("Fiber 3 %", 0, 100, 0)

        blend = {f1: p1, f2: p2}
        if f3 != "(none)" and p3 > 0:
            blend[f3] = p3

    base, co2_breakdown = compute_base_metrics(blend, fiber_df)

    co2_mul = float(process_df.loc[process, "co2_multiplier"])
    water_mul = float(process_df.loc[process, "water_multiplier"])
    micro_adj = float(process_df.loc[process, "microplastic_adjust"])

    co2 = base.co2_kg_per_kg * co2_mul
    water = base.water_l_per_kg * water_mul
    micro = min(100.0, base.microplastic_risk + micro_adj)

    score = compute_score(co2, water, micro)

    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1])
    with c1:
        badge = "High" if score.score_0_100 >= 75 else "Medium" if score.score_0_100 >= 45 else "Low"
        _metric_card("Sustainability Score", f"{score.score_0_100:.0f}/100", f"Process: {process}", badge=f"Confidence: {badge}")
    with c2:
        st.plotly_chart(_gauge("CO₂ (kg CO₂e / kg)", co2, 0, 16), use_container_width=True)
    with c3:
        st.plotly_chart(_gauge("Water (L / kg)", water, 0, 12000), use_container_width=True)
    with c4:
        st.plotly_chart(_gauge("Microplastic Risk", micro, 0, 100), use_container_width=True)

    st.divider()
    left, right = st.columns([1, 1])

    with left:
        st.subheader("Impact Breakdown (CO₂ contribution)")
        labels = list(co2_breakdown.keys())
        values = [float(v) for v in co2_breakdown.values()]
        fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.5)])
        fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Explainability")
        st.write(
            f"""
- **Fiber blend CO₂ (base):** {base.co2_kg_per_kg:.2f} kg/kg  
- **Process multiplier (CO₂):** ×{co2_mul:.2f} → **Final CO₂:** {co2:.2f} kg/kg  

- **Water (base):** {base.water_l_per_kg:.0f} L/kg  
- **Process multiplier (Water):** ×{water_mul:.2f} → **Final Water:** {water:.0f} L/kg  

- **Microplastic (base):** {base.microplastic_risk:.0f}  
- **Process adjustment:** +{micro_adj:.0f} → **Final Microplastic:** {micro:.0f}
"""
        )