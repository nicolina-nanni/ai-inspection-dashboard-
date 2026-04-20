# Case Study: AI-Powered Ultrasound Inspection Dashboard

## Challenge

Battery manufacturers using ultrasound inspection systems generate massive volumes of per-cell quality data, but the people who need it most - process and quality engineers on the factory floor - don't have the domain expertise to interpret it. They know a cell failed, but not why. They can see a yield dip, but can't connect it to a root cause.

Today, this interpretation gap is filled by the inspection system vendor's team: manually building spreadsheets, generating plots, identifying outliers, and explaining what the data means. This works during customer onboarding, but it doesn't scale. Every engagement feels bespoke. Root cause investigations take hours or days of back-and-forth. And when the vendor team isn't actively looking, defects get missed.

**The core problem isn't visualization - it's interpretation.** A traditional dashboard can show charts. What factory engineers actually need is something that explains what those charts are telling them.

## Solution

An AI-powered inspection dashboard that replaces the "expert in the room" with intelligent, self-serve analytics. The dashboard translates raw ultrasound metrics into plain-language insights that any engineer can act on - no domain expertise required.

### Design Principles
- **Factory-floor-first UX.** Start from the physical tray layout engineers already know. Let them pull the thread deeper as needed.
- **AI as interpreter, not oracle.** Every AI insight is framed as a "possible explanation," never a diagnosis. The engineer confirms or dismisses.
- **Human-in-the-loop everywhere.** AI suggests, humans decide. No automated corrective actions.
- **Show your work.** Always surface the underlying data alongside AI interpretation. Never hide the numbers.

### Three-Layer Architecture

**Layer 1: Tray View (Daily Monitoring)**
Visual grid mirroring the physical battery tray, color-coded by inspection status. Engineers select a production line, batch, and tray to see cell-level metrics at a glance. Tap any cell for details: amplitude, time-of-flight, frequency, uniformity, defect classification with per-type probabilities.

**Layer 2: Trends & Comparisons (Weekly Review)**
Time-series analysis of quality metrics and yield across lines, batches, and time ranges. AI-generated commentary surfaces patterns a non-expert would miss: calibration drift, systematic shifts, anomalous clusters. Metric distributions help identify whether issues are isolated or systemic.

**Layer 3: AI Analyst (Root Cause Investigation)**
Natural language Q&A interface for exploring inspection data. Ask questions like "Why is Line 2's yield dropping?" or "What's different about the recent batches on Line 1?" The AI analyst combines statistical pattern detection with domain-aware interpretation to surface possible root causes with supporting evidence.

A dynamic insights sidebar proactively flags detected anomalies with confirm/dismiss buttons, creating a feedback loop that keeps the human in control.

## Product Thinking

### Why AI, Not Just Software
The gap isn't data access - it's understanding. Traditional BI tools can slice and filter data, but they can't tell an engineer that a cluster of void defects in specific tray positions is consistent with adhesive application issues, or that a subtle uniformity drop across an entire production line indicates a systemic process problem that existing thresholds are missing.

AI bridges the interpretation gap by:
1. Translating statistical patterns into plain-language explanations
2. Connecting anomaly signatures to domain-specific root causes
3. Proactively surfacing issues the engineer wouldn't know to look for
4. Generating the narrative analysis that domain experts currently produce manually

### Architecture Decisions
- **Rule-based pattern detection over pure LLM inference.** Statistical analysis (drift detection, spatial clustering, baseline comparison) provides deterministic, explainable foundations. LLM layer adds natural language interpretation on top. This hybrid approach is more reliable and auditable than end-to-end LLM reasoning.
- **No RAG for structured data.** Inspection metrics are tabular and well-defined. Pass them directly to the analysis engine rather than embedding documents. RAG would add complexity without value here. (V2 could add RAG with vendor knowledge base for deeper domain context.)
- **Per-type defect probabilities over single severity scores.** Mirrors how ML models actually classify defects. A cell might have high void probability but low delamination probability - collapsing to a single number loses the signal engineers need for root cause analysis.

### Risks and Guardrails
- **AI hallucination on root causes.** Mitigated by "possible explanations" framing, confidence indicators, and always showing underlying data.
- **Over-trust.** Mitigated by keeping raw metrics visible alongside every AI interpretation and requiring human confirmation for all insights.
- **Novel defect types.** The system flags when data patterns fall outside known categories rather than forcing a classification.

## Embedded Data Patterns

The synthetic dataset (8,640 cells across 3 production lines) includes three realistic, discoverable patterns:

1. **Line 1 - Calibration Drift.** Time-of-flight readings progressively shift upward across batches (baseline ~45.0 to ~46.5 in batch 3), suggesting sensor calibration degradation. Yield remains acceptable, but the trend is heading toward threshold violations.

2. **Line 2 - Spatial Defect Cluster.** Trays 12-15 show concentrated void defects dragging line yield to ~93%. The spatial pattern is consistent with a localized process issue (e.g., adhesive application in a specific tray zone).

3. **Line 3 - Systemic Low Uniformity.** Average uniformity of 0.840 vs. 0.919 on other lines. Cells still pass OK/NG thresholds, so this is a hidden quality issue - the kind of thing that only surfaces through cross-line comparison and would be missed by threshold-based monitoring alone.

## What I'd Build Next

1. **LLM-powered natural language Q&A.** The current rule-based analyst handles 8+ question categories. Adding an LLM layer would enable truly open-ended exploration - follow-up questions, comparisons the system wasn't explicitly designed for, plain-language summaries exportable to reports.

2. **Customer-specific calibration.** Tray sizes, metric baselines, and defect type distributions vary by cell chemistry and customer. The dashboard should adapt its thresholds and analysis to each deployment.

3. **Historical pattern library.** As engineers confirm or dismiss AI-flagged insights, build a library of validated patterns. Over time, the system learns which root cause hypotheses are most credible for specific anomaly signatures.

4. **Alert integration.** Push proactive notifications when the system detects a new pattern mid-shift, rather than waiting for the engineer to open the dashboard.

5. **RAG with domain knowledge.** Connect to the vendor knowledge base (Confluence, technical PDFs) so the AI can reference established troubleshooting procedures and historical resolutions.

## Technical Details

- **Stack:** Python, Streamlit, Plotly, Pandas
- **Data:** 8,640 synthetic inspection records (3 lines x 3 batches x 15 trays x 64 cells)
- **Analysis Engine:** 775 lines of rule-based pattern detection and natural language response generation
- **Dashboard:** 445 lines, three-tab layout with interactive Plotly visualizations
- **No external API dependencies.** Fully functional without LLM API keys.

## Process

This project followed a structured product development sprint:

| Phase | Focus | Output |
|-------|-------|--------|
| 1. Product Thinking | 5-Question Framework, user research, AI opportunity mapping | Product brief with thesis, features, risks |
| 2. UX + Data Model | 3-layer information architecture, data schema design | Feature spec, layout plan, synthetic data model |
| 3. Build | Synthetic data generation, Streamlit app, visualization layers | Working 3-tab dashboard with interactive charts |
| 4. AI Analysis | Pattern detection engine, Q&A system, human-in-the-loop | Rule-based analysis with plain-language insights |
| 5. Portfolio Package | Case study, documentation, deployment | This document |
