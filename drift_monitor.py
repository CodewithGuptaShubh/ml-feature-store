import mysql.connector
import numpy as np
from datetime import datetime

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root123",
        database="feature_store"
    )

def get_feature_values_for_batch(feature_name, from_time, to_time):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT CAST(fv.feature_value AS DECIMAL(10,6))
        FROM feature_values fv
        JOIN feature_registry fr ON fv.feature_id = fr.id
        WHERE fr.feature_name = %s
        AND fv.valid_from >= %s
        AND fv.valid_from < %s
        AND fv.valid_to IS NULL
    """, (feature_name, from_time, to_time))

    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    return [float(row[0]) for row in rows if row[0] is not None]

def detect_drift(feature_name, baseline_from, baseline_to, new_from, new_to, threshold=0.3):
    print(f"\n── Drift Report: {feature_name} ──────────────────")

    baseline_values = get_feature_values_for_batch(
        feature_name, baseline_from, baseline_to
    )
    new_values = get_feature_values_for_batch(
        feature_name, new_from, new_to
    )

    if not baseline_values or not new_values:
        print("  Not enough data to compare.")
        return

    baseline_mean = np.mean(baseline_values)
    baseline_std = np.std(baseline_values)
    new_mean = np.mean(new_values)
    new_std = np.std(new_values)

    mean_change = abs(new_mean - baseline_mean) / (baseline_mean + 1e-9)

    print(f"  Baseline: mean={baseline_mean:.4f}, std={baseline_std:.4f} ({len(baseline_values)} samples)")
    print(f"  New data: mean={new_mean:.4f}, std={new_std:.4f} ({len(new_values)} samples)")
    print(f"  Mean change: {mean_change*100:.1f}%")

    if mean_change > threshold:
        print(f"  ⚠ DRIFT DETECTED: mean changed by more than {threshold*100:.0f}%")
    else:
        print(f"  ✓ No significant drift detected")

    print("──────────────────────────────────────────────\n")

if __name__ == "__main__":
    print("Running drift detection...\n")

    # We only have one batch right now so we simulate drift
    # by splitting our existing data into two halves by entity id
    # In a real system these would be two different time windows

    conn = get_connection()
    cursor = conn.cursor()

    # Get median entity id to split data in half
    cursor.execute("SELECT MIN(id), MAX(id) FROM entities")
    min_id, max_id = cursor.fetchone()
    mid_id = (min_id + max_id) // 2

    # Get valid_from timestamp of our batch
    cursor.execute("SELECT MIN(valid_from), MAX(valid_from) FROM feature_values")
    min_time, max_time = cursor.fetchone()

    cursor.close()
    conn.close()

    print(f"Data range: {min_time} to {max_time}")
    print(f"Entity id range: {min_id} to {max_id}, split at {mid_id}")

    # For simulation: compare annotation_count and annotation_density
    # between first half and second half of entities
    # We do this by temporarily treating two sub-ranges as "batches"

    conn = get_connection()
    cursor = conn.cursor()

    def get_values_by_entity_range(feature_name, id_from, id_to):
        cursor.execute("""
            SELECT CAST(fv.feature_value AS DECIMAL(10,6))
            FROM feature_values fv
            JOIN feature_registry fr ON fv.feature_id = fr.id
            JOIN entities e ON fv.entity_id = e.id
            WHERE fr.feature_name = %s
            AND e.id >= %s AND e.id < %s
        """, (feature_name, id_from, id_to))
        rows = cursor.fetchall()
        return [float(row[0]) for row in rows if row[0] is not None]

    for feature_name in ["annotation_count", "annotation_density"]:
        first_half = get_values_by_entity_range(feature_name, min_id, mid_id)
        second_half = get_values_by_entity_range(feature_name, mid_id, max_id)

        if not first_half or not second_half:
            continue

        mean1 = np.mean(first_half)
        std1 = np.std(first_half)
        mean2 = np.mean(second_half)
        std2 = np.std(second_half)
        mean_change = abs(mean2 - mean1) / (mean1 + 1e-9)

        print(f"\n── Drift Report: {feature_name} ──────────────────")
        print(f"  First half:  mean={mean1:.4f}, std={std1:.4f} ({len(first_half)} samples)")
        print(f"  Second half: mean={mean2:.4f}, std={std2:.4f} ({len(second_half)} samples)")
        print(f"  Mean change: {mean_change*100:.1f}%")

        if mean_change > 0.3:
            print(f"  ⚠ DRIFT DETECTED: mean changed by more than 30%")
        else:
            print(f"  ✓ No significant drift detected")
        print("──────────────────────────────────────────────")

    cursor.close()
    conn.close()