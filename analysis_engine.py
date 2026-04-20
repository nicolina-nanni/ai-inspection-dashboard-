"""
Rule-Based Analysis Engine for Liminal AI Inspector
====================================================
Pattern detection, plain-language insights, and Q&A for inspection data.

Operates without an LLM API key - demonstrates the "AI as the Liminal
engineer in the room" thesis using domain-encoded rules.

When an LLM is available, this engine's outputs can be augmented with
more natural language and deeper reasoning (v2 feature).

Metrics: amplitude, tof, mean_frequency, uniformity
Defect probabilities: void_probability, delamination_probability, contamination_probability
"""

from dataclasses import dataclass, field
import pandas as pd
import numpy as np
from typing import Optional


@dataclass
class Pattern:
    """A detected anomaly pattern."""
    title: str
    summary: str
    severity: str  # "critical", "warning", "info"
    affected_scope: str = ""
    recommendations: list = field(default_factory=list)
    data: dict = field(default_factory=dict)


class AnalysisEngine:
    """Rule-based analysis engine for ultrasound inspection data."""

    # Thresholds
    YIELD_WARNING = 97.0
    YIELD_CRITICAL = 95.0
    TOF_DRIFT_THRESHOLD = 2.0
    UNIFORMITY_THRESHOLD = 0.87
    DEFECT_PROB_HIGH = 0.3
    TRAY_NG_THRESHOLD = 2

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.lines = sorted(df["line"].unique())
        self.global_stats = self._compute_global_stats()
        self.line_stats = self._compute_line_stats()

    def _compute_global_stats(self) -> dict:
        return {
            "amplitude_mean": self.df["amplitude"].mean(),
            "amplitude_std": self.df["amplitude"].std(),
            "tof_mean": self.df["tof"].mean(),
            "tof_std": self.df["tof"].std(),
            "frequency_mean": self.df["mean_frequency"].mean(),
            "frequency_std": self.df["mean_frequency"].std(),
            "uniformity_mean": self.df["uniformity"].mean(),
            "uniformity_std": self.df["uniformity"].std(),
            "overall_yield": (self.df["status"] == "OK").mean() * 100,
            "total_cells": len(self.df),
            "total_ng": (self.df["status"] == "NG").sum(),
        }

    def _compute_line_stats(self) -> dict:
        stats = {}
        for line in self.lines:
            ldf = self.df[self.df["line"] == line]
            stats[line] = {
                "yield": (ldf["status"] == "OK").mean() * 100,
                "ng_count": (ldf["status"] == "NG").sum(),
                "cell_count": len(ldf),
                "amplitude_mean": ldf["amplitude"].mean(),
                "tof_mean": ldf["tof"].mean(),
                "frequency_mean": ldf["mean_frequency"].mean(),
                "uniformity_mean": ldf["uniformity"].mean(),
                "void_prob_mean": ldf["void_probability"].mean(),
                "delam_prob_mean": ldf["delamination_probability"].mean(),
                "contam_prob_mean": ldf["contamination_probability"].mean(),
            }
        return stats

    # ==========================================
    # PATTERN DETECTION
    # ==========================================

    def detect_patterns(self) -> list[Pattern]:
        patterns = []
        patterns.extend(self._detect_yield_issues())
        patterns.extend(self._detect_tof_drift())
        patterns.extend(self._detect_uniformity_issues())
        patterns.extend(self._detect_tray_clusters())
        patterns.extend(self._detect_defect_concentration())
        severity_order = {"critical": 0, "warning": 1, "info": 2}
        patterns.sort(key=lambda p: severity_order.get(p.severity, 3))
        return patterns

    def _detect_yield_issues(self) -> list[Pattern]:
        patterns = []
        for line in self.lines:
            ldf = self.df[self.df["line"] == line]
            line_yield = (ldf["status"] == "OK").mean() * 100

            if line_yield < self.YIELD_CRITICAL:
                batch_yields = {}
                for batch, bdf in ldf.groupby("batch_id"):
                    batch_yields[batch] = (bdf["status"] == "OK").mean() * 100

                worst_batch = min(batch_yields, key=batch_yields.get)
                ng_df = ldf[ldf["status"] == "NG"]
                top_defect = ng_df["defect_type"].mode().iloc[0] if len(ng_df) > 0 else "unknown"

                patterns.append(Pattern(
                    title=f"{line}: Yield critically low at {line_yield:.1f}%",
                    summary=(
                        f"{line} is running at {line_yield:.1f}% yield, well below the "
                        f"{self.YIELD_CRITICAL}% threshold. "
                        f"Worst batch: {worst_batch} ({batch_yields[worst_batch]:.1f}%). "
                        f"Primary defect type: **{top_defect}** "
                        f"({len(ng_df)} NG cells total)."
                    ),
                    severity="critical",
                    affected_scope=f"{line}, all batches",
                    recommendations=[
                        f"Investigate {top_defect} defect root cause on {line}",
                        f"Check batch {worst_batch} trays for spatial patterns",
                        "Review recent maintenance or material changes",
                    ],
                    data={"line": line, "yield": line_yield, "batch_yields": batch_yields},
                ))

            elif line_yield < self.YIELD_WARNING:
                patterns.append(Pattern(
                    title=f"{line}: Yield below target at {line_yield:.1f}%",
                    summary=(
                        f"{line} yield is {line_yield:.1f}%, approaching the warning "
                        f"threshold. Monitor closely."
                    ),
                    severity="warning",
                    affected_scope=line,
                    recommendations=["Monitor next batch for improvement or further decline"],
                ))
        return patterns

    def _detect_tof_drift(self) -> list[Pattern]:
        patterns = []
        for line in self.lines:
            ldf = self.df[self.df["line"] == line]
            batches = sorted(ldf["batch_id"].unique())

            batch_tof = []
            for batch in batches:
                bdf = ldf[ldf["batch_id"] == batch]
                batch_tof.append({
                    "batch": batch,
                    "mean_tof": bdf["tof"].mean(),
                    "std_tof": bdf["tof"].std(),
                })

            if len(batch_tof) >= 2:
                first_tof = batch_tof[0]["mean_tof"]
                last_tof = batch_tof[-1]["mean_tof"]
                drift = last_tof - first_tof

                if abs(drift) > self.TOF_DRIFT_THRESHOLD:
                    direction = "increasing" if drift > 0 else "decreasing"
                    patterns.append(Pattern(
                        title=f"{line}: ToF drift detected ({direction})",
                        summary=(
                            f"Time-of-Flight on {line} is {direction} across batches. "
                            f"First batch mean: {first_tof:.1f} μs, "
                            f"latest batch: {last_tof:.1f} μs "
                            f"(drift of {drift:+.1f} μs). "
                            f"This pattern is consistent with transducer calibration drift "
                            f"or coupling medium degradation."
                        ),
                        severity="warning",
                        affected_scope=f"{line}, batch {batches[-1]}",
                        recommendations=[
                            "Check transducer calibration on this line",
                            "Verify coupling medium application",
                            "Compare with calibration reference sample",
                            "Schedule recalibration if drift continues",
                        ],
                        data={"line": line, "drift": drift, "batch_tof": batch_tof},
                    ))
        return patterns

    def _detect_uniformity_issues(self) -> list[Pattern]:
        patterns = []
        global_uni = self.global_stats["uniformity_mean"]

        for line in self.lines:
            line_uni = self.line_stats[line]["uniformity_mean"]
            offset = global_uni - line_uni

            if line_uni < self.UNIFORMITY_THRESHOLD:
                ldf = self.df[self.df["line"] == line]
                batch_uni = ldf.groupby("batch_id")["uniformity"].mean()
                all_low = all(u < self.UNIFORMITY_THRESHOLD for u in batch_uni)

                patterns.append(Pattern(
                    title=f"{line}: Uniformity below threshold ({line_uni:.3f})",
                    summary=(
                        f"{line} average uniformity is {line_uni:.3f}, "
                        f"below the {self.UNIFORMITY_THRESHOLD} threshold "
                        f"(global average: {global_uni:.3f}, offset: {offset:.3f}). "
                        f"{'This is consistent across ALL batches, suggesting a systematic equipment issue.' if all_low else 'This varies by batch - investigate recent changes.'}"
                        f"\n\n**Note:** Cells may still pass OK/NG thresholds despite low uniformity, "
                        f"but this indicates reduced inspection confidence and potential "
                        f"quality risk that warrants investigation."
                    ),
                    severity="warning",
                    affected_scope=f"{line}, all batches" if all_low else line,
                    recommendations=[
                        "Check ultrasound transducer alignment on this line",
                        "Verify fixture/coupling consistency",
                        "Compare uniformity distribution with reference baseline",
                        "Consider recalibration or transducer replacement",
                    ],
                    data={"line": line, "uniformity": line_uni, "offset": offset},
                ))
        return patterns

    def _detect_tray_clusters(self) -> list[Pattern]:
        patterns = []
        for line in self.lines:
            ldf = self.df[self.df["line"] == line]

            for batch in ldf["batch_id"].unique():
                bdf = ldf[ldf["batch_id"] == batch]
                tray_ng = bdf.groupby("tray_number").apply(
                    lambda x: (x["status"] == "NG").sum()
                ).reset_index(name="ng_count")

                problem_trays = tray_ng[tray_ng["ng_count"] >= self.TRAY_NG_THRESHOLD]

                if len(problem_trays) >= 2:
                    tray_nums = sorted(problem_trays["tray_number"].tolist())
                    consecutive = all(
                        tray_nums[i + 1] - tray_nums[i] <= 2
                        for i in range(len(tray_nums) - 1)
                    )

                    total_ng = problem_trays["ng_count"].sum()
                    cluster_cells = bdf[bdf["tray_number"].isin(tray_nums)]
                    ng_cells = cluster_cells[cluster_cells["status"] == "NG"]
                    top_defect = (
                        ng_cells["defect_type"].mode().iloc[0]
                        if len(ng_cells) > 0
                        else "mixed"
                    )

                    tray_range = f"Trays {tray_nums[0]}-{tray_nums[-1]}"

                    patterns.append(Pattern(
                        title=f"{line}/{batch}: Defect cluster in {tray_range}",
                        summary=(
                            f"{'Consecutive' if consecutive else 'Multiple'} trays "
                            f"({tray_range}) in {batch} show elevated defect rates "
                            f"({total_ng} NG cells). "
                            f"Primary defect: **{top_defect}**. "
                            f"{'A consecutive tray cluster suggests a process issue that worsens through the batch - check adhesive application, material feed, or fixture alignment at these tray positions.' if consecutive else 'Scattered pattern - may indicate material lot variation.'}"
                        ),
                        severity="critical",
                        affected_scope=f"{line}, {batch}, {tray_range}",
                        recommendations=[
                            f"Inspect {top_defect} defect mechanism at {tray_range}",
                            "Check if pattern repeats across batches at same positions",
                            "Review process parameters logged during these trays",
                            "Compare with adjacent tray positions for contrast",
                        ],
                        data={
                            "line": line,
                            "batch": batch,
                            "trays": tray_nums,
                            "ng_count": total_ng,
                            "defect": top_defect,
                        },
                    ))
        return patterns

    def _detect_defect_concentration(self) -> list[Pattern]:
        patterns = []
        ng = self.df[self.df["status"] == "NG"]

        if len(ng) < 5:
            return patterns

        type_counts = ng["defect_type"].value_counts()
        total_ng = len(ng)
        dominant_type = type_counts.index[0]
        dominant_pct = type_counts.iloc[0] / total_ng * 100

        if dominant_pct > 80 and total_ng > 10:
            patterns.append(Pattern(
                title=f"Defect concentration: {dominant_pct:.0f}% are {dominant_type}",
                summary=(
                    f"Out of {total_ng} NG cells across all lines, "
                    f"{dominant_pct:.0f}% ({type_counts.iloc[0]}) are **{dominant_type}** defects. "
                    f"This strong concentration suggests a single root cause rather than "
                    f"random failures across multiple mechanisms."
                ),
                severity="info",
                affected_scope="All lines",
                recommendations=[
                    f"Focus root cause investigation on {dominant_type} mechanism",
                    "Check if this concentration is line-specific or global",
                    f"Review process parameters known to correlate with {dominant_type} defects",
                ],
            ))
        return patterns

    # ==========================================
    # AI COMMENTARY (for Trends tab)
    # ==========================================

    def get_commentary(self, line: str, metric: str) -> str:
        ldf = self.df[self.df["line"] == line]
        line_stat = self.line_stats[line]
        global_stat = self.global_stats

        metric_labels = {
            "amplitude": "Amplitude",
            "tof": "Time of Flight",
            "mean_frequency": "Mean Frequency",
            "uniformity": "Uniformity",
            "void_probability": "Void Probability",
            "delamination_probability": "Delamination Probability",
            "contamination_probability": "Contamination Probability",
        }
        label = metric_labels.get(metric, metric)

        line_mean = ldf[metric].mean()
        line_std = ldf[metric].std()

        batches = sorted(ldf["batch_id"].unique())
        batch_means = [ldf[ldf["batch_id"] == b][metric].mean() for b in batches]

        if len(batch_means) >= 2:
            trend = batch_means[-1] - batch_means[0]
            if abs(trend) > line_std * 0.5:
                trend_str = "trending upward" if trend > 0 else "trending downward"
            else:
                trend_str = "stable"
        else:
            trend_str = "insufficient data for trend"

        if metric in ["amplitude", "tof", "mean_frequency", "uniformity"]:
            global_mean = global_stat[f"{metric}_mean"] if metric != "mean_frequency" else global_stat["frequency_mean"]
            offset = line_mean - global_mean
            comparison = (
                f"{'above' if offset > 0 else 'below'} global average by {abs(offset):.3f}"
                if abs(offset) > line_std * 0.3
                else "in line with global average"
            )
        else:
            comparison = ""

        commentary = f"**{label} on {line}:** Mean = {line_mean:.3f} (σ = {line_std:.3f}). "
        commentary += f"Across batches: {trend_str}. "
        if comparison:
            commentary += f"This line is {comparison}. "

        if metric == "tof" and trend_str != "stable":
            commentary += (
                "ToF drift across batches can indicate transducer calibration issues "
                "or changes in coupling medium. Check calibration schedule."
            )
        elif metric == "uniformity" and line_mean < self.UNIFORMITY_THRESHOLD:
            commentary += (
                "Low uniformity suggests inconsistent inspection coverage. "
                "This may reduce confidence in defect detection even when cells pass."
            )
        elif metric == "void_probability" and line_mean > 0.1:
            commentary += (
                "Elevated void probability across the line warrants investigation "
                "into adhesive/electrolyte application processes."
            )
        elif metric == "amplitude" and trend_str != "stable":
            commentary += (
                "Amplitude shifts can indicate changes in material properties, "
                "coupling quality, or transducer performance."
            )

        return commentary

    # ==========================================
    # Q&A SYSTEM
    # ==========================================

    def answer_question(self, question: str) -> str:
        q = question.lower().strip()

        if any(w in q for w in ["yield drop", "yield low", "failing", "ng cells", "causing"]):
            return self._answer_yield_issue(q)
        elif any(w in q for w in ["compare", "comparison", "all lines", "three lines", "overview"]):
            return self._answer_line_comparison()
        elif any(w in q for w in ["worst", "problem", "trouble", "investigate first", "priority"]):
            return self._answer_worst_performers(q)
        elif any(w in q for w in ["calibration", "drift", "tof", "time of flight"]):
            return self._answer_calibration(q)
        elif any(w in q for w in ["tray", "position", "spatial", "cluster"]):
            return self._answer_tray_analysis(q)
        elif any(w in q for w in ["uniformity", "uniform", "consistency"]):
            return self._answer_uniformity(q)
        elif any(w in q for w in ["defect", "void", "delam", "contam"]):
            return self._answer_defect_analysis(q)
        elif any(w in q for w in ["line 1"]):
            return self._answer_line_detail("Line 1")
        elif any(w in q for w in ["line 2"]):
            return self._answer_line_detail("Line 2")
        elif any(w in q for w in ["line 3"]):
            return self._answer_line_detail("Line 3")
        else:
            return self._answer_general(q)

    def _answer_yield_issue(self, q: str) -> str:
        worst_line = min(self.line_stats, key=lambda l: self.line_stats[l]["yield"])
        ws = self.line_stats[worst_line]
        ldf = self.df[self.df["line"] == worst_line]
        ng = ldf[ldf["status"] == "NG"]

        response = f"### Yield Analysis\n\n"
        response += f"**{worst_line}** has the lowest yield at **{ws['yield']:.1f}%** "
        response += f"({ws['ng_count']} NG out of {ws['cell_count']} cells).\n\n"

        if len(ng) > 0:
            top_defect = ng["defect_type"].mode().iloc[0]
            defect_count = (ng["defect_type"] == top_defect).sum()
            response += f"**Primary defect:** {top_defect} ({defect_count} of {len(ng)} NG cells)\n\n"

            tray_ng = ng.groupby("tray_number").size()
            if tray_ng.max() >= 3:
                worst_trays = tray_ng[tray_ng >= 3].index.tolist()
                response += (
                    f"**Spatial pattern detected:** NG cells are concentrated in "
                    f"Trays {', '.join(str(t) for t in worst_trays)}. "
                    f"This suggests a position-dependent process issue rather than "
                    f"random variation.\n\n"
                )

            mean_void = ng["void_probability"].mean()
            mean_delam = ng["delamination_probability"].mean()
            response += (
                f"**Average defect probabilities (NG cells):** "
                f"Void: {mean_void:.1%}, Delamination: {mean_delam:.1%}\n\n"
            )

        response += (
            "**Possible explanations:**\n"
            "- Position-dependent issue: adhesive application, fixture alignment, or material feed\n"
            "- Process parameter drift during batch production\n"
            "- Material lot variation\n\n"
            "*These are suggested root causes based on data patterns. "
            "Confirm with process logs and physical inspection.*"
        )
        return response

    def _answer_line_comparison(self) -> str:
        response = "### Line Comparison\n\n"
        response += "| Line | Yield | Amplitude | ToF | Frequency | Uniformity |\n"
        response += "|------|-------|-----------|-----|-----------|------------|\n"

        for line in self.lines:
            s = self.line_stats[line]
            response += (
                f"| {line} | {s['yield']:.1f}% | {s['amplitude_mean']:.3f} | "
                f"{s['tof_mean']:.1f} μs | {s['frequency_mean']:.2f} MHz | "
                f"{s['uniformity_mean']:.3f} |\n"
            )

        response += "\n**Key observations:**\n\n"
        yields = {l: self.line_stats[l]["yield"] for l in self.lines}
        worst = min(yields, key=yields.get)
        response += f"1. **{worst}** has the lowest yield ({yields[worst]:.1f}%) - investigate first\n"

        tofs = {l: self.line_stats[l]["tof_mean"] for l in self.lines}
        tof_range = max(tofs.values()) - min(tofs.values())
        if tof_range > 1.0:
            outlier = max(tofs, key=tofs.get)
            response += (
                f"2. **{outlier}** shows elevated ToF ({tofs[outlier]:.1f} μs) "
                f"- possible calibration drift\n"
            )

        unis = {l: self.line_stats[l]["uniformity_mean"] for l in self.lines}
        low_uni = {l: u for l, u in unis.items() if u < self.UNIFORMITY_THRESHOLD}
        if low_uni:
            for l, u in low_uni.items():
                response += (
                    f"3. **{l}** has low uniformity ({u:.3f}) - "
                    f"cells may pass but inspection confidence is reduced\n"
                )
        return response

    def _answer_worst_performers(self, q: str) -> str:
        response = "### Priority Investigation List\n\n"
        tray_ng = self.df.groupby(["line", "batch_id", "tray_number"]).apply(
            lambda x: (x["status"] == "NG").sum()
        ).reset_index(name="ng_count")
        worst_trays = tray_ng[tray_ng["ng_count"] > 0].sort_values("ng_count", ascending=False)

        if len(worst_trays) > 0:
            response += "**Worst trays (by NG cell count):**\n\n"
            response += "| Line | Batch | Tray | NG Cells |\n"
            response += "|------|-------|------|----------|\n"
            for _, row in worst_trays.head(10).iterrows():
                response += (
                    f"| {row['line']} | {row['batch_id']} | "
                    f"Tray {int(row['tray_number'])} | {int(row['ng_count'])} |\n"
                )

        response += "\n**Recommended investigation order:**\n\n"
        patterns = self.detect_patterns()
        critical = [p for p in patterns if p.severity == "critical"]
        warnings = [p for p in patterns if p.severity == "warning"]

        if critical:
            response += "🔴 **Critical - address immediately:**\n"
            for p in critical:
                response += f"- {p.title}\n"
        if warnings:
            response += "\n🟡 **Warning - investigate soon:**\n"
            for p in warnings:
                response += f"- {p.title}\n"
        return response

    def _answer_calibration(self, q: str) -> str:
        response = "### Calibration Analysis (Time-of-Flight)\n\n"
        for line in self.lines:
            ldf = self.df[self.df["line"] == line]
            batches = sorted(ldf["batch_id"].unique())
            batch_tof = [(b, ldf[ldf["batch_id"] == b]["tof"].mean()) for b in batches]

            response += f"**{line}:**\n"
            for batch, mean_tof in batch_tof:
                response += f"- {batch}: mean ToF = {mean_tof:.1f} μs\n"

            if len(batch_tof) >= 2:
                drift = batch_tof[-1][1] - batch_tof[0][1]
                if abs(drift) > self.TOF_DRIFT_THRESHOLD:
                    response += f"- ⚠️ **Drift detected: {drift:+.1f} μs** across batches. This is consistent with calibration drift.\n"
                else:
                    response += f"- ✅ Stable (drift: {drift:+.1f} μs)\n"
            response += "\n"

        response += (
            "**What ToF drift means:**\n"
            "Time-of-Flight measures how long the ultrasound pulse takes to travel "
            "through the cell. Drift over time typically indicates:\n"
            "- Transducer calibration shifting\n"
            "- Coupling medium (water/gel) degradation or inconsistency\n"
            "- Temperature changes affecting sound velocity\n\n"
            "*Recommendation: compare current readings against the calibration "
            "reference sample. If drift exceeds specification, recalibrate.*"
        )
        return response

    def _answer_tray_analysis(self, q: str) -> str:
        response = "### Tray Position Analysis\n\n"
        for line in self.lines:
            ldf = self.df[self.df["line"] == line]
            tray_stats = ldf.groupby("tray_number").agg(
                ng_count=("status", lambda x: (x == "NG").sum()),
                mean_void=("void_probability", "mean"),
                mean_uni=("uniformity", "mean"),
            ).reset_index()

            problem_trays = tray_stats[tray_stats["ng_count"] > 0]
            if len(problem_trays) > 0:
                response += f"**{line} - trays with defects:**\n\n"
                response += "| Tray | NG Cells | Avg Void Prob | Avg Uniformity |\n"
                response += "|------|----------|---------------|----------------|\n"
                for _, row in problem_trays.sort_values("ng_count", ascending=False).iterrows():
                    response += (
                        f"| Tray {int(row['tray_number'])} | {int(row['ng_count'])} | "
                        f"{row['mean_void']:.1%} | {row['mean_uni']:.3f} |\n"
                    )
                response += "\n"
            else:
                response += f"**{line}:** No tray-level defect patterns\n\n"
        return response

    def _answer_uniformity(self, q: str) -> str:
        response = "### Uniformity Analysis\n\n"
        for line in self.lines:
            s = self.line_stats[line]
            status = "⚠️" if s["uniformity_mean"] < self.UNIFORMITY_THRESHOLD else "✅"
            response += (
                f"**{line}:** {status} Mean uniformity = {s['uniformity_mean']:.3f} "
                f"(global avg: {self.global_stats['uniformity_mean']:.3f})\n\n"
            )

        low_lines = [l for l in self.lines if self.line_stats[l]["uniformity_mean"] < self.UNIFORMITY_THRESHOLD]
        if low_lines:
            response += (
                f"**{', '.join(low_lines)}** {'is' if len(low_lines) == 1 else 'are'} "
                f"below the {self.UNIFORMITY_THRESHOLD} threshold.\n\n"
                "**What low uniformity means:**\n"
                "Uniformity measures how consistent the ultrasound response is across "
                "the cell area. Low uniformity may indicate:\n"
                "- Inconsistent coupling between transducer and cell\n"
                "- Cell layer thickness variation\n"
                "- Transducer alignment issues\n\n"
                "**Important:** Cells can still pass OK/NG thresholds with low uniformity, "
                "but the inspection itself is less reliable. A cell marked OK with "
                "low uniformity has higher uncertainty than one with high uniformity."
            )
        else:
            response += "All lines within uniformity targets. ✅"
        return response

    def _answer_defect_analysis(self, q: str) -> str:
        response = "### Defect Analysis\n\n"
        ng = self.df[self.df["status"] == "NG"]

        if len(ng) == 0:
            return response + "No defects detected in the current dataset. ✅"

        response += f"**Total NG cells:** {len(ng)} out of {len(self.df):,} ({len(ng)/len(self.df)*100:.1f}%)\n\n"

        type_counts = ng["defect_type"].value_counts()
        response += "**By defect type:**\n"
        for dtype, count in type_counts.items():
            pct = count / len(ng) * 100
            mean_prob = ng[ng["defect_type"] == dtype][f"{dtype}_probability"].mean()
            response += f"- **{dtype}:** {count} cells ({pct:.0f}%), avg probability: {mean_prob:.1%}\n"

        response += "\n**By line:**\n"
        for line in self.lines:
            line_ng = ng[ng["line"] == line]
            if len(line_ng) > 0:
                top = line_ng["defect_type"].mode().iloc[0]
                response += f"- **{line}:** {len(line_ng)} NG cells (primary: {top})\n"
            else:
                response += f"- **{line}:** No defects\n"
        return response

    def _answer_line_detail(self, line: str) -> str:
        if line not in self.line_stats:
            return f"Line '{line}' not found in data."

        s = self.line_stats[line]
        ldf = self.df[self.df["line"] == line]

        response = f"### {line} Detailed Analysis\n\n"
        response += f"**Yield:** {s['yield']:.1f}% ({s['ng_count']} NG / {s['cell_count']} cells)\n\n"
        response += "**Metrics:**\n"
        response += f"- Amplitude: {s['amplitude_mean']:.3f}\n"
        response += f"- ToF: {s['tof_mean']:.1f} μs\n"
        response += f"- Frequency: {s['frequency_mean']:.2f} MHz\n"
        response += f"- Uniformity: {s['uniformity_mean']:.3f}\n\n"

        response += "**Batch breakdown:**\n\n"
        response += "| Batch | Yield | Avg ToF | Avg Uniformity | NG Cells |\n"
        response += "|-------|-------|---------|----------------|----------|\n"
        for batch in sorted(ldf["batch_id"].unique()):
            bdf = ldf[ldf["batch_id"] == batch]
            b_yield = (bdf["status"] == "OK").mean() * 100
            b_tof = bdf["tof"].mean()
            b_uni = bdf["uniformity"].mean()
            b_ng = (bdf["status"] == "NG").sum()
            response += f"| {batch} | {b_yield:.1f}% | {b_tof:.1f} | {b_uni:.3f} | {b_ng} |\n"

        response += "\n**Key findings:**\n"
        patterns = self.detect_patterns()
        line_patterns = [p for p in patterns if line in p.affected_scope or line in p.title]
        if line_patterns:
            for p in line_patterns:
                icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(p.severity, "⚪")
                response += f"- {icon} {p.title}\n"
        else:
            response += "- No anomalous patterns detected on this line ✅\n"
        return response

    def _answer_general(self, q: str) -> str:
        response = "### Data Overview\n\n"
        gs = self.global_stats
        response += f"**Dataset:** {gs['total_cells']:,} cells across "
        response += f"{self.df['batch_id'].nunique()} batches on {len(self.lines)} lines\n\n"
        response += f"**Overall yield:** {gs['overall_yield']:.1f}% ({gs['total_ng']} NG cells)\n\n"
        response += "**Per-line summary:**\n"
        for line in self.lines:
            s = self.line_stats[line]
            response += f"- {line}: {s['yield']:.1f}% yield, {s['ng_count']} NG\n"
        response += (
            "\n**Try asking:**\n"
            "- 'What's causing the yield drop on Line 2?'\n"
            "- 'Compare all three lines'\n"
            "- 'Is there a calibration issue?'\n"
            "- 'Show me the worst performing trays'\n"
            "- 'Tell me about Line 1'\n"
        )
        return response
