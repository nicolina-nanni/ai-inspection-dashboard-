# Liminal AI Inspector

AI-Powered Ultrasound Inspection Dashboard for Battery Manufacturing.

Built as a portfolio project demonstrating end-to-end AI product development: from product thinking and UX design through build, AI integration, and evaluation.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the dashboard
streamlit run app.py
```

To regenerate synthetic data:
```bash
python generate_data.py
```

## Project Structure

```
├── app.py                  # Main Streamlit dashboard (445 lines, 3-layer UX)
├── analysis_engine.py      # AI analysis engine (775 lines, pattern detection + Q&A)
├── generate_data.py        # Synthetic data generator with embedded patterns
├── requirements.txt        # Python dependencies
├── data/
│   └── inspection_data.csv # 8,640 synthetic inspection records
├── PRODUCT-BRIEF.md        # Product brief (Phase 1)
├── CASE-STUDY.md           # Portfolio case study (Phase 5)
└── COURSE-PLAN.md          # Sprint plan
```

## Dashboard Layers

1. **Tray View** (Layer 1) - Visual grid mirroring the physical battery tray, color-coded by inspection status. Select line, batch, and tray. Tap any cell for metrics: amplitude, time-of-flight, mean frequency, uniformity, defect classification with per-type probabilities.

2. **Trends & Comparisons** (Layer 2) - Quality and yield time series across lines and batches. Metric distributions. AI-generated commentary surfacing patterns: calibration drift, systematic shifts, anomalous clusters.

3. **AI Analyst** (Layer 3) - Natural language Q&A for root cause investigation. Dynamic insights sidebar with proactive anomaly detection. Confirm/dismiss buttons for human-in-the-loop feedback.

## Data Patterns

The synthetic dataset (8,640 cells: 3 lines x 3 batches x 15 trays x 64 cells) includes three embedded, discoverable patterns:

- **Line 1 - Calibration Drift**: ToF readings shift upward across batches (~45.0 to ~46.5), suggesting sensor calibration degradation
- **Line 2 - Spatial Defect Cluster**: Trays 12-15 show concentrated void defects, dragging yield to ~93%
- **Line 3 - Systemic Low Uniformity**: Average 0.840 vs 0.919 on other lines. Cells still pass thresholds - a hidden quality issue only visible through cross-line comparison

## AI Analysis Engine

Rule-based pattern detection and natural language response generation. No external API dependencies required.

- **Pattern detection**: temporal drift, spatial clustering, baseline offsets, defect concentration
- **Q&A system**: answers 8+ question categories with domain-specific plain-language responses
- **Proactive insights**: automatically surfaces anomalies with severity and recommended actions
- **Human-in-the-loop**: confirm/dismiss feedback on every AI-generated insight

Can be augmented with LLM API calls for open-ended natural language Q&A.
