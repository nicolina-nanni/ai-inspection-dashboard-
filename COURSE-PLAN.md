# AI Product Building Sprint
## Portfolio Project: AI-Powered Ultrasound Inspection Dashboard for Batteries

**Timeline:** 8-10 hours (Weekend of April 18-20, 2026)
**Stack:** Streamlit + Python
**Deliverables:** Live dashboard + case study + demo

---

## Phase 1: Product Definition (1 hr)
- 5-Question Framework for problem validation
- AI opportunity mapping (4D Method)
- Mini AI PRD with architecture decisions

## Phase 2: AI Architecture & UX Design (1 hr)
- Feature specification with AI capability mapping
- 3-layer information architecture (Tray View / Trends / AI Analyst)
- Data model design

## Phase 3: Build the Foundation (3 hrs)
- Synthetic data generation with embedded patterns
- Streamlit dashboard with interactive Plotly visualizations
- Three-tab layout mirroring information architecture

## Phase 4: AI Analysis Engine (1 hr)
- Rule-based pattern detection (drift, clusters, baselines)
- Natural language Q&A system
- Human-in-the-loop confirm/dismiss

## Phase 5: Polish & Portfolio Package (2 hrs)
- Case study writeup
- GitHub repo + README
- Streamlit Cloud deployment (optional)
- Demo recording (optional)

---

## Appendix: Tool Stack Comparison

### Cursor + Claude Code (Coding Layer)
Direct AI-in-editor experience. Claude reads/writes/runs code in your local project. Fast iteration, instant diffs, native git. Best for: heads-down coding sessions where you want tight feedback loops.

**Tradeoffs vs Vellum flow:** No persistent memory (every session starts cold), no background work, no cross-tool integration (Gmail, Telegram, etc.), no product context accumulation. Pure coding tool.

### OpenClaw (Open-Source Assistant Layer)
Open-source personal AI assistant (361k GitHub stars). Persistent memory, skill ecosystem (ClawhHub), workflow engine (Lobster), cross-platform. Fills the same role as Vellum - the always-on context and orchestration layer.

### The Full Stack (What the Maven Course Teaches)
| Layer | Tools | Purpose |
|-------|-------|---------|
| Persistent AI partner | Vellum / OpenClaw | Memory, context, integrations, background work |
| Code generation | Cursor / Claude Code | Fast local code iteration |
| Workflow automation | n8n | API connections, triggers, scheduled jobs |
| Rapid UI prototyping | Lovable / Dyad | Build interfaces without code |

These are layers, not alternatives. The "power user PM" stack combines a persistent assistant (context + orchestration) with a coding tool (fast iteration) and optionally workflow automation for connecting services.

---

## Maven Syllabus Coverage Map
| Maven Module | Where It Shows Up |
|---|---|
| AI Opportunity Identification (4D, 5-Question) | Phase 1 |
| AI Experience Design (3P, HitL, Autonomy Levels) | Phase 2 |
| Output Optimization (Prompting, RAG, Fine-tuning) | Phase 3 |
| Evaluation Suites (Golden Sets, Red Teaming) | Phase 4 |
| Agentic Architecture (Sense/Plan/Act) | Phase 3 (if applicable) |
| LLM Selection (cost/latency/quality) | Phase 1 + Phase 3 |
