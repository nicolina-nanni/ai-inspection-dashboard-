"""
Liminal AI Inspector - Ultrasound Inspection Dashboard
=====================================================
AI-powered battery cell quality monitoring with 3-layer drill-down.

Layer 1: Tray View - 8x8 cell grid, color-coded by status
Layer 2: Trends & Comparisons - Time series, distributions, AI commentary
Layer 3: AI Analyst - Pattern detection, Q&A, root cause suggestions

Metrics: amplitude, tof, mean_frequency, uniformity
Defect: status (OK/NG), defect_type, void/delamination/contamination probability

Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import StringIO
from analysis_engine import AnalysisEngine

# === Page Config ===
st.set_page_config(
    page_title="Liminal AI Inspector",
    page_icon="🔋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# === Load Data ===
@st.cache_data
def load_data():
    df = pd.read_csv("data/inspection_data.csv", parse_dates=["timestamp"])
    return df

@st.cache_resource
def get_engine(df_json):
    df = pd.read_json(StringIO(df_json))
    return AnalysisEngine(df)

df = load_data()
engine = get_engine(df.to_json())

# === Sidebar ===
st.sidebar.title("🔋 Liminal AI Inspector")
st.sidebar.markdown("Ultrasound Inspection Dashboard")
st.sidebar.divider()

# Global filters
lines = sorted(df["line"].unique())
selected_line = st.sidebar.selectbox("Production Line", lines)
line_df = df[df["line"] == selected_line]

batches = sorted(line_df["batch_id"].unique())
selected_batch = st.sidebar.selectbox("Batch", batches)
batch_df = line_df[line_df["batch_id"] == selected_batch]

# Sidebar summary
st.sidebar.divider()
st.sidebar.markdown("### Quick Stats")
total_cells = len(batch_df)
ok_cells = (batch_df["status"] == "OK").sum()
ng_cells = (batch_df["status"] == "NG").sum()
yield_pct = ok_cells / total_cells * 100 if total_cells > 0 else 0
st.sidebar.metric("Batch Yield", f"{yield_pct:.1f}%")
st.sidebar.metric("Cells", f"{ok_cells} OK / {ng_cells} NG")

# Overall line stats
line_yield = (line_df["status"] == "OK").mean() * 100
st.sidebar.metric("Line Yield (all batches)", f"{line_yield:.1f}%")

# === Tabs ===
tab1, tab2, tab3 = st.tabs(["🔍 Tray View", "📈 Trends & Comparisons", "🤖 AI Analyst"])

# ============================================
# TAB 1: TRAY VIEW
# ============================================
with tab1:
    st.header("Tray View")
    st.caption("Visual cell inspection grid - tap any cell for details")

    # Tray selector
    trays = sorted(batch_df["tray_number"].unique())
    tray_cols = st.columns([2, 4])
    with tray_cols[0]:
        selected_tray = st.selectbox("Tray", trays, format_func=lambda x: f"Tray {x}")

    tray_df = batch_df[batch_df["tray_number"] == selected_tray]

    # Tray-level summary
    with tray_cols[1]:
        tray_ok = (tray_df["status"] == "OK").sum()
        tray_ng = (tray_df["status"] == "NG").sum()
        tray_yield = tray_ok / len(tray_df) * 100 if len(tray_df) > 0 else 0
        st.metric(
            "Tray Yield",
            f"{tray_yield:.1f}%",
            delta=f"{tray_ng} NG cells" if tray_ng > 0 else "All OK",
            delta_color="inverse" if tray_ng > 0 else "normal",
        )

    # Build 8x8 heatmap
    grid = np.zeros((8, 8))
    hover_text = [["" for _ in range(8)] for _ in range(8)]

    for _, cell in tray_df.iterrows():
        r = int(cell["cell_row"]) - 1
        c = int(cell["cell_col"]) - 1

        # Color by max defect probability (0=clean, 1=high defect)
        max_prob = max(
            cell["void_probability"],
            cell["delamination_probability"],
            cell["contamination_probability"],
        )
        grid[r][c] = max_prob

        hover_text[r][c] = (
            f"<b>{cell['cell_id']}</b><br>"
            f"Status: {cell['status']}<br>"
            f"Amplitude: {cell['amplitude']:.3f}<br>"
            f"ToF: {cell['tof']:.1f} μs<br>"
            f"Frequency: {cell['mean_frequency']:.2f} MHz<br>"
            f"Uniformity: {cell['uniformity']:.3f}<br>"
            f"---<br>"
            f"Void: {cell['void_probability']:.1%}<br>"
            f"Delam: {cell['delamination_probability']:.1%}<br>"
            f"Contam: {cell['contamination_probability']:.1%}"
        )

    # Create heatmap
    fig_tray = go.Figure(
        data=go.Heatmap(
            z=grid,
            text=hover_text,
            hoverinfo="text",
            colorscale=[
                [0, "#2ecc71"],      # Green - clean
                [0.25, "#f1c40f"],   # Yellow - watch
                [0.5, "#e67e22"],    # Orange - concern
                [1.0, "#e74c3c"],    # Red - defect
            ],
            zmin=0,
            zmax=1,
            colorbar=dict(title="Max Defect<br>Probability"),
            xgap=2,
            ygap=2,
        )
    )
    fig_tray.update_layout(
        title=f"Tray {selected_tray} | {selected_batch} | {selected_line}",
        xaxis=dict(
            title="Column",
            tickmode="array",
            tickvals=list(range(8)),
            ticktext=[f"C{i+1}" for i in range(8)],
        ),
        yaxis=dict(
            title="Row",
            tickmode="array",
            tickvals=list(range(8)),
            ticktext=[f"R{i+1}" for i in range(8)],
            autorange="reversed",
        ),
        height=500,
        margin=dict(t=60),
    )

    st.plotly_chart(fig_tray, use_container_width=True)

    # Cell detail on click - show all trays summary below
    st.subheader("All Trays in Batch")
    tray_summary = []
    for t in trays:
        t_df = batch_df[batch_df["tray_number"] == t]
        t_ng = (t_df["status"] == "NG").sum()
        t_yield = (t_df["status"] == "OK").mean() * 100
        max_void = t_df["void_probability"].max()
        max_delam = t_df["delamination_probability"].max()
        tray_summary.append({
            "Tray": f"Tray {t}",
            "Yield": f"{t_yield:.1f}%",
            "NG Cells": t_ng,
            "Max Void Prob": f"{max_void:.1%}",
            "Max Delam Prob": f"{max_delam:.1%}",
            "Avg Uniformity": f"{t_df['uniformity'].mean():.3f}",
        })

    summary_df = pd.DataFrame(tray_summary)

    # Highlight rows with NG cells
    def highlight_ng(row):
        if row["NG Cells"] > 0:
            return ["background-color: #ffeaa7"] * len(row)
        return [""] * len(row)

    st.dataframe(
        summary_df.style.apply(highlight_ng, axis=1),
        use_container_width=True,
        hide_index=True,
    )


# ============================================
# TAB 2: TRENDS & COMPARISONS
# ============================================
with tab2:
    st.header("Trends & Comparisons")

    # Metric selector
    metric_options = {
        "amplitude": "Amplitude",
        "tof": "Time of Flight (μs)",
        "mean_frequency": "Mean Frequency (MHz)",
        "uniformity": "Uniformity",
        "void_probability": "Void Probability",
        "delamination_probability": "Delamination Probability",
        "contamination_probability": "Contamination Probability",
    }
    selected_metric = st.selectbox(
        "Metric",
        list(metric_options.keys()),
        format_func=lambda x: metric_options[x],
    )

    # Comparison mode
    compare_mode = st.radio(
        "Compare by",
        ["Across Lines", "Across Batches", "Across Trays"],
        horizontal=True,
    )

    if compare_mode == "Across Lines":
        # Box plot by line
        fig_trend = px.box(
            df,
            x="line",
            y=selected_metric,
            color="line",
            title=f"{metric_options[selected_metric]} by Line",
            points=False,
        )
        st.plotly_chart(fig_trend, use_container_width=True)

        # Yield comparison
        yield_by_line = df.groupby("line").apply(
            lambda x: (x["status"] == "OK").mean() * 100
        ).reset_index(name="yield_pct")
        fig_yield = px.bar(
            yield_by_line,
            x="line",
            y="yield_pct",
            color="line",
            title="Yield by Line",
            text="yield_pct",
        )
        fig_yield.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_yield.update_yaxes(range=[85, 101])
        st.plotly_chart(fig_yield, use_container_width=True)

    elif compare_mode == "Across Batches":
        # Trend over batches for selected line
        batch_stats = line_df.groupby("batch_id").agg(
            mean_val=(selected_metric, "mean"),
            std_val=(selected_metric, "std"),
            yield_pct=("status", lambda x: (x == "OK").mean() * 100),
        ).reset_index()

        fig_batch = go.Figure()
        fig_batch.add_trace(go.Scatter(
            x=batch_stats["batch_id"],
            y=batch_stats["mean_val"],
            mode="lines+markers",
            name="Mean",
            error_y=dict(type="data", array=batch_stats["std_val"], visible=True),
        ))
        fig_batch.update_layout(
            title=f"{metric_options[selected_metric]} across Batches ({selected_line})",
            xaxis_title="Batch",
            yaxis_title=metric_options[selected_metric],
        )
        st.plotly_chart(fig_batch, use_container_width=True)

    elif compare_mode == "Across Trays":
        # Trend over trays within selected batch
        tray_stats = batch_df.groupby("tray_number").agg(
            mean_val=(selected_metric, "mean"),
            ng_count=("status", lambda x: (x == "NG").sum()),
        ).reset_index()

        fig_tray_trend = go.Figure()
        fig_tray_trend.add_trace(go.Bar(
            x=tray_stats["tray_number"],
            y=tray_stats["mean_val"],
            name=metric_options[selected_metric],
            marker_color=[
                "#e74c3c" if ng > 0 else "#2ecc71"
                for ng in tray_stats["ng_count"]
            ],
        ))
        fig_tray_trend.update_layout(
            title=f"{metric_options[selected_metric]} by Tray ({selected_batch})",
            xaxis_title="Tray Number",
            yaxis_title=metric_options[selected_metric],
        )
        st.plotly_chart(fig_tray_trend, use_container_width=True)

    # AI Commentary section
    st.divider()
    st.subheader("🤖 AI Commentary")
    commentary = engine.get_commentary(selected_line, selected_metric)
    st.info(commentary)

    # Distribution view
    st.subheader("Distribution")
    col1, col2 = st.columns(2)
    with col1:
        fig_hist = px.histogram(
            line_df,
            x=selected_metric,
            color="status",
            nbins=50,
            title=f"{metric_options[selected_metric]} Distribution ({selected_line})",
            color_discrete_map={"OK": "#2ecc71", "NG": "#e74c3c"},
            barmode="overlay",
            opacity=0.7,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    with col2:
        # Defect probability scatter if looking at a standard metric
        if selected_metric in ["amplitude", "tof", "mean_frequency", "uniformity"]:
            fig_scatter = px.scatter(
                line_df,
                x=selected_metric,
                y="void_probability",
                color="status",
                color_discrete_map={"OK": "#2ecc71", "NG": "#e74c3c"},
                title=f"{metric_options[selected_metric]} vs Void Probability",
                opacity=0.4,
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
        else:
            # Show defect type breakdown
            ng_line = line_df[line_df["status"] == "NG"]
            if len(ng_line) > 0:
                fig_defect = px.pie(
                    ng_line,
                    names="defect_type",
                    title=f"Defect Type Breakdown ({selected_line})",
                    color_discrete_sequence=["#e74c3c", "#e67e22", "#9b59b6"],
                )
                st.plotly_chart(fig_defect, use_container_width=True)
            else:
                st.success(f"No defects detected on {selected_line}")


# ============================================
# TAB 3: AI ANALYST
# ============================================
with tab3:
    st.header("🤖 AI Analyst")
    st.caption(
        "AI-powered inspection insights. All suggestions are *possible explanations* - "
        "confirm or dismiss based on your process knowledge."
    )

    # Auto-detected patterns
    st.subheader("Detected Patterns")
    patterns = engine.detect_patterns()

    if not patterns:
        st.success("No significant anomalies detected across all lines.")
    else:
        for i, p in enumerate(patterns):
            severity_icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(
                p.severity, "⚪"
            )
            with st.expander(f"{severity_icon} {p.title}", expanded=(p.severity == "critical")):
                st.markdown(p.summary)

                if p.affected_scope:
                    st.markdown(f"**Scope:** {p.affected_scope}")

                if p.recommendations:
                    st.markdown("**Possible actions:**")
                    for rec in p.recommendations:
                        st.markdown(f"- {rec}")

                # Human-in-the-loop: confirm or dismiss
                col_a, col_b, col_c = st.columns([1, 1, 4])
                with col_a:
                    if st.button("✅ Confirm", key=f"confirm_{i}"):
                        st.success("Insight confirmed - flagged for follow-up")
                with col_b:
                    if st.button("❌ Dismiss", key=f"dismiss_{i}"):
                        st.warning("Insight dismissed")

    # Q&A Interface
    st.divider()
    st.subheader("Ask a Question")
    st.caption("Ask about your inspection data in plain language")

    # Quick question buttons
    quick_qs = [
        "What's causing the yield drop on Line 2?",
        "Compare all three lines",
        "Show me the worst performing trays",
        "Is there a calibration issue on Line 1?",
        "What should I investigate first?",
    ]

    q_cols = st.columns(len(quick_qs))
    selected_quick = None
    for i, q in enumerate(quick_qs):
        with q_cols[i]:
            if st.button(q, key=f"quick_{i}", use_container_width=True):
                selected_quick = q

    user_question = st.text_input(
        "Or type your own question:",
        value=selected_quick if selected_quick else "",
        placeholder="e.g., Why are trays 12-15 failing on Line 2?",
    )

    if user_question:
        with st.spinner("Analyzing..."):
            answer = engine.answer_question(user_question)
        st.markdown("---")
        st.markdown(answer)


# ============================================
# FOOTER
# ============================================
st.markdown("---")
foot_l, foot_r = st.columns([3, 1])
with foot_l:
    st.caption(
        "Liminal AI Inspector v0.3 | AI-Powered Quality Monitoring | "
        "Built with Streamlit + Plotly"
    )
with foot_r:
    st.caption(f"{len(df):,} cells | {df['batch_id'].nunique()} batches | {df['tray_id'].nunique()} trays")
