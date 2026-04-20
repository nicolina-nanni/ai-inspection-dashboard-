"""
Synthetic Ultrasound Inspection Data Generator
Generates realistic battery cell inspection data for the Liminal AI Inspector dashboard.

Metrics (per Nicolina's specs):
- Standard: amplitude, tof, mean_frequency, uniformity
- Defect: status (OK/NG), defect_type, defect_probability per type
  (void_probability, delamination_probability, contamination_probability)

Scale: 3 lines, 3 batches per line, 960 cells per batch (15 trays of 64)
Total: 8,640 cells

Tray: 8x8 grid (64 cells)
Batch: 15 trays

Embedded patterns (for interesting exploration):
1. Line 1: Good quality overall, but last batch shows gradual ToF drift (calibration issue)
2. Line 2: Good overall, but tray positions 12-15 consistently show elevated void probability
   (adhesive application issue at end of batch)
3. Line 3: Systemic ~10% lower uniformity across all cells (equipment baseline issue)
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)

# === Configuration ===
N_LINES = 3
BATCHES_PER_LINE = 3
TRAYS_PER_BATCH = 15
CELLS_PER_TRAY = 64  # 8x8 grid
CELLS_PER_BATCH = TRAYS_PER_BATCH * CELLS_PER_TRAY  # 960

# Defect types
DEFECT_TYPES = ["void", "delamination", "contamination"]

# Thresholds for OK/NG decision (based on max defect probability)
NG_THRESHOLD = 0.5  # If any defect probability > 0.5, cell is NG

# === Baseline distributions (healthy cells) ===
BASELINE = {
    "amplitude": {"mean": 0.75, "std": 0.06},
    "tof": {"mean": 45.0, "std": 2.0},        # microseconds
    "mean_frequency": {"mean": 5.0, "std": 0.3},  # MHz
    "uniformity": {"mean": 0.92, "std": 0.04},    # 0-1 scale
    "void_prob": {"mean": 0.05, "std": 0.03},
    "delam_prob": {"mean": 0.03, "std": 0.02},
    "contam_prob": {"mean": 0.02, "std": 0.015},
}


def generate_cell_data(
    line: int,
    batch_idx: int,
    tray_idx: int,
    cell_row: int,
    cell_col: int,
    base_time: datetime,
    pattern_params: dict,
) -> dict:
    """Generate a single cell's inspection data."""

    # Base metrics with noise
    amplitude = np.random.normal(BASELINE["amplitude"]["mean"], BASELINE["amplitude"]["std"])
    tof = np.random.normal(BASELINE["tof"]["mean"], BASELINE["tof"]["std"])
    mean_frequency = np.random.normal(BASELINE["mean_frequency"]["mean"], BASELINE["mean_frequency"]["std"])
    uniformity = np.random.normal(BASELINE["uniformity"]["mean"], BASELINE["uniformity"]["std"])

    # Base defect probabilities
    void_prob = abs(np.random.normal(BASELINE["void_prob"]["mean"], BASELINE["void_prob"]["std"]))
    delam_prob = abs(np.random.normal(BASELINE["delam_prob"]["mean"], BASELINE["delam_prob"]["std"]))
    contam_prob = abs(np.random.normal(BASELINE["contam_prob"]["mean"], BASELINE["contam_prob"]["std"]))

    # === Apply patterns ===

    # Pattern 1: Line 1, last batch - ToF drift (calibration issue)
    if pattern_params.get("tof_drift"):
        drift_factor = pattern_params["tof_drift"]
        tof += drift_factor * np.random.normal(1.0, 0.3)
        # Drifting ToF also slightly increases delamination probability
        delam_prob += drift_factor * 0.03

    # Pattern 2: Line 2, trays 12-15 - elevated void probability (adhesive issue)
    if pattern_params.get("void_cluster"):
        void_boost = pattern_params["void_cluster"]
        void_prob += void_boost * np.random.normal(1.0, 0.2)
        amplitude -= void_boost * 0.05  # Voids reduce amplitude

    # Pattern 3: Line 3 - systemic lower uniformity
    if pattern_params.get("uniformity_offset"):
        offset = pattern_params["uniformity_offset"]
        uniformity -= offset
        mean_frequency -= offset * 0.5  # Slight frequency impact too

    # Add occasional random spikes (realistic noise)
    if np.random.random() < 0.008:  # ~0.8% random anomalies
        spike_type = np.random.choice(DEFECT_TYPES)
        if spike_type == "void":
            void_prob += np.random.uniform(0.3, 0.6)
        elif spike_type == "delamination":
            delam_prob += np.random.uniform(0.3, 0.5)
        else:
            contam_prob += np.random.uniform(0.25, 0.5)

    # Clamp values to realistic ranges
    amplitude = np.clip(amplitude, 0.1, 1.0)
    tof = np.clip(tof, 30.0, 65.0)
    mean_frequency = np.clip(mean_frequency, 2.0, 8.0)
    uniformity = np.clip(uniformity, 0.3, 1.0)
    void_prob = np.clip(void_prob, 0.0, 1.0)
    delam_prob = np.clip(delam_prob, 0.0, 1.0)
    contam_prob = np.clip(contam_prob, 0.0, 1.0)

    # Determine OK/NG status
    max_defect_prob = max(void_prob, delam_prob, contam_prob)
    status = "NG" if max_defect_prob > NG_THRESHOLD else "OK"

    # Determine primary defect type (highest probability if NG)
    if status == "NG":
        probs = {"void": void_prob, "delamination": delam_prob, "contamination": contam_prob}
        defect_type = max(probs, key=probs.get)
    else:
        defect_type = "none"

    # Timestamp: batches are ~4 hours apart, trays ~15 min, cells ~1 sec
    cell_offset = (
        batch_idx * timedelta(hours=4)
        + tray_idx * timedelta(minutes=15)
        + (cell_row * 8 + cell_col) * timedelta(seconds=1)
    )

    batch_id = f"L{line}-B{batch_idx + 1:02d}"
    tray_id = f"{batch_id}-T{tray_idx + 1:02d}"
    cell_id = f"{tray_id}-R{cell_row + 1}C{cell_col + 1}"

    return {
        "cell_id": cell_id,
        "batch_id": batch_id,
        "tray_id": tray_id,
        "line": f"Line {line}",
        "tray_number": tray_idx + 1,
        "cell_row": cell_row + 1,
        "cell_col": cell_col + 1,
        "timestamp": base_time + cell_offset,
        "amplitude": round(amplitude, 4),
        "tof": round(tof, 2),
        "mean_frequency": round(mean_frequency, 3),
        "uniformity": round(uniformity, 4),
        "void_probability": round(void_prob, 4),
        "delamination_probability": round(delam_prob, 4),
        "contamination_probability": round(contam_prob, 4),
        "defect_type": defect_type,
        "status": status,
    }


def generate_all_data() -> pd.DataFrame:
    """Generate the full synthetic inspection dataset."""
    records = []
    base_time = datetime(2026, 4, 14, 6, 0, 0)  # Monday morning start

    for line in range(1, N_LINES + 1):
        line_base = base_time + timedelta(hours=(line - 1) * 0.5)  # Stagger lines slightly

        for batch_idx in range(BATCHES_PER_LINE):
            for tray_idx in range(TRAYS_PER_BATCH):
                for row in range(8):
                    for col in range(8):
                        # Determine which patterns apply
                        pattern_params = {}

                        # Pattern 1: Line 1, batch 3 (last batch) - ToF drift
                        if line == 1 and batch_idx == 2:
                            # Drift gets worse through the batch (by tray)
                            drift_strength = 2.5 + (tray_idx / TRAYS_PER_BATCH) * 4.0
                            pattern_params["tof_drift"] = drift_strength

                        # Pattern 2: Line 2, trays 12-15 in every batch - void cluster
                        if line == 2 and tray_idx >= 11:  # trays 12-15 (0-indexed: 11-14)
                            void_strength = 0.2 + (tray_idx - 11) * 0.1
                            pattern_params["void_cluster"] = void_strength

                        # Pattern 3: Line 3 - systemic uniformity issue
                        if line == 3:
                            pattern_params["uniformity_offset"] = 0.08

                        record = generate_cell_data(
                            line=line,
                            batch_idx=batch_idx,
                            tray_idx=tray_idx,
                            cell_row=row,
                            cell_col=col,
                            base_time=line_base,
                            pattern_params=pattern_params,
                        )
                        records.append(record)

    df = pd.DataFrame(records)
    return df


if __name__ == "__main__":
    df = generate_all_data()
    df.to_csv("data/inspection_data.csv", index=False)

    print(f"Generated {len(df):,} cells")
    print(f"Lines: {df['line'].nunique()}")
    print(f"Batches: {df['batch_id'].nunique()}")
    print(f"Trays: {df['tray_id'].nunique()}")
    print(f"Cells per batch: {len(df) // df['batch_id'].nunique()}")
    print(f"OK: {(df['status'] == 'OK').sum():,} ({(df['status'] == 'OK').mean() * 100:.1f}%)")
    print(f"NG: {(df['status'] == 'NG').sum():,} ({(df['status'] == 'NG').mean() * 100:.1f}%)")
    print()

    print("Defect types (NG cells only):")
    ng = df[df["status"] == "NG"]
    for defect, count in ng["defect_type"].value_counts().items():
        print(f"  {defect}: {count}")
    print()

    print("Stats by line:")
    for line, grp in df.groupby("line"):
        print(f"  {line}: yield={((grp['status'] == 'OK').mean() * 100):.1f}%, "
              f"mean_uniformity={grp['uniformity'].mean():.3f}, "
              f"mean_tof={grp['tof'].mean():.1f}, "
              f"mean_amplitude={grp['amplitude'].mean():.3f}")
    print()

    print("Defect probability stats:")
    for col in ["void_probability", "delamination_probability", "contamination_probability"]:
        print(f"  {col}: mean={df[col].mean():.4f}, max={df[col].max():.4f}, "
              f">0.5 count={((df[col] > 0.5).sum())}")
