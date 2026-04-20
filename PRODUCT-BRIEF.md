# Product Brief: AI-Powered Ultrasound Inspection Dashboard

## Problem Statement
Process and quality engineers at battery manufacturing plants receive ultrasound inspection data from Liminal's automated systems but lack the expertise to interpret it independently. Today, they rely on Liminal's team to manually build spreadsheets, generate plots, identify outliers, and explain what the data means. This creates a bottleneck that doesn't scale, makes every customer engagement feel bespoke, and risks missed defects when Liminal isn't actively hand-holding.

## Target User
**Primary:** Process / quality engineer on the factory floor
- Monitors inspection systems during production (daily)
- Performs root cause analysis when defects are found (weekly)
- Needs to make pass/fail decisions quickly and confidently
- Does NOT have deep UT domain expertise

**Secondary:** Plant/quality manager reviewing aggregate quality trends

## Why AI (Not Just Software)
A traditional dashboard can show charts and tables. But the core gap isn't visualization - it's **interpretation**. The user doesn't know what the numbers mean. They need something that can:
- Explain WHY a cell failed in plain language (not just flag it red)
- Identify patterns across batches that a non-expert would miss
- Suggest root causes based on the type of anomaly detected
- Generate the kind of analysis that Liminal engineers currently do manually

This is the difference between "here's a chart" and "here's what this chart is telling you."

## AI Features (Proposed)

### Feature 1: Real-Time Quality Monitor (Daily Use)
**What:** Live view of incoming inspection data with AI-powered pass/fail classification and plain-language explanations
**AI Role:** Translates raw metrics into actionable status. When a cell fails, explains what type of defect was detected and its severity in terms the engineer understands.
**Capability:** LLM with structured prompting + threshold logic
**Non-AI alternative:** Engineer stares at numbers, calls Liminal

### Feature 2: AI Inspection Analyst (Weekly Deep Dive)
**What:** Natural language interface to explore inspection data. "Show me all cells from Line 3 this week with void defects" or "What's causing the yield drop on Batch 2847?"
**AI Role:** Translates natural language questions into data queries, then interprets the results with domain context
**Capability:** LLM with data tool use / structured output
**Non-AI alternative:** Liminal builds a custom spreadsheet for each question

### Feature 3: Automated Root Cause Insights
**What:** When anomalies cluster, AI proactively surfaces potential root causes based on patterns (e.g., "Cells from positions 12-18 on Line 2 are showing elevated void rates - this pattern is consistent with adhesive application issues")
**AI Role:** Pattern recognition across inspection data + domain knowledge to hypothesize causes
**Capability:** Statistical analysis + LLM interpretation
**Non-AI alternative:** Tribal knowledge from experienced Liminal engineers

### Feature 4: SPC Dashboard with AI Commentary
**What:** Standard SPC control charts (X-bar, R-charts) with AI-generated commentary on trends, shifts, and out-of-control conditions
**AI Role:** Monitors control chart patterns and explains them. "Upper control limit breached 3 times this week on Line 1 - this suggests a systematic shift, not random variation"
**Capability:** Statistical process control algorithms + LLM narrative
**Non-AI alternative:** Engineer needs SPC training to interpret control charts

## Success Metrics
- **Adoption:** Customer can perform daily quality monitoring without calling Liminal
- **Time to insight:** Root cause investigation drops from hours/days (waiting for Liminal) to minutes
- **Defect catch rate:** No regression vs. manual Liminal analysis
- **Scale:** Same dashboard serves multiple customers with minimal customization

## What We're NOT Building
- Not replacing the actual ML inspection models (those already exist)
- Not building a full MES/ERP integration (out of scope for prototype)
- Not handling raw ultrasound signal processing (that's upstream)
- Not automating corrective actions (human-in-the-loop for all decisions)

## Risks & Guardrails
1. **AI hallucination on root causes:** The AI might suggest incorrect root causes. Guardrail: always present as "possible explanations" with confidence indicators, never as definitive diagnoses.
2. **Over-trust:** Engineers might stop thinking critically. Guardrail: always show the underlying data alongside AI interpretation. Never hide the numbers.
3. **Domain accuracy:** LLM may not have deep UT/battery inspection knowledge. Mitigation: domain context injected via system prompts and structured data.
4. **False sense of security:** Dashboard shows "all OK" but misses a novel defect type. Guardrail: flag when data falls outside the model's training distribution.

## Architecture Decision
- **LLM for interpretation/explanation** - high value, moderate risk (guardrailed)
- **Traditional analytics for SPC/thresholds** - proven, deterministic, no AI needed
- **Hybrid for root cause** - statistical pattern detection feeds into LLM for narrative
- **No fine-tuning needed** - prompt engineering with domain context is sufficient for prototype
- **No RAG needed** - data is structured and passed directly; no document retrieval

## Cost/Latency/Quality Tradeoff
For prototype: prioritize quality of insights over cost. Use GPT-4o or Claude for interpretation quality. In production, could optimize with smaller models for routine pass/fail commentary and reserve frontier models for root cause analysis.
