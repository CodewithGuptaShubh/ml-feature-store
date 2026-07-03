import mysql.connector
from datetime import datetime

# ── database connection ──────────────────────────────────────────
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root123",
        database="feature_store"
    )

# ── list all registered features ─────────────────────────────────
def list_features():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT feature_name, description, data_type, created_at
        FROM feature_registry
        ORDER BY feature_name
    """)
    
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    print("\n── Registered Features ──────────────────")
    for row in rows:
        print(f"  {row[0]} ({row[2]}): {row[1]}")
    print("─────────────────────────────────────────\n")

# ── get all features for one entity at a point in time ───────────
def get_features(entity_name, as_of=None):
    if as_of is None:
        as_of = datetime.now()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            fr.feature_name,
            fv.feature_value,
            fv.valid_from
        FROM feature_values fv
        JOIN entities e ON fv.entity_id = e.id
        JOIN feature_registry fr ON fv.feature_id = fr.id
        WHERE e.entity_name = %s
        AND fv.valid_from <= %s
        AND (fv.valid_to IS NULL OR fv.valid_to > %s)
        ORDER BY fr.feature_name
    """, (entity_name, as_of, as_of))
    
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    if not rows:
        print(f"No features found for '{entity_name}' as of {as_of}")
        return {}
    
    result = {}
    print(f"\n── Features for: {entity_name} ──")
    print(f"   As of: {as_of}")
    print(f"─────────────────────────────────────────")
    for row in rows:
        result[row[0]] = row[1]
        print(f"  {row[0]}: {row[1]}")
    print("─────────────────────────────────────────\n")
    
    return result

# ── get one specific feature for one entity at a point in time ───
def get_feature(entity_name, feature_name, as_of=None):
    if as_of is None:
        as_of = datetime.now()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT fv.feature_value, fv.valid_from
        FROM feature_values fv
        JOIN entities e ON fv.entity_id = e.id
        JOIN feature_registry fr ON fv.feature_id = fr.id
        WHERE e.entity_name = %s
        AND fr.feature_name = %s
        AND fv.valid_from <= %s
        AND (fv.valid_to IS NULL OR fv.valid_to > %s)
    """, (entity_name, feature_name, as_of, as_of))
    
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not row:
        print(f"Feature '{feature_name}' not found for '{entity_name}'")
        return None
    
    print(f"\n  {feature_name}: {row[0]} (as of {row[1]})\n")
    return row[0]


# ── test all functions when script is run directly ────────────────
if __name__ == "__main__":
    
    print("Testing feature store functions...\n")
    
    # Test 1: list all features
    list_features()
    
    # Test 2: get all features for one image
    test_image = "SBWN2C12_ME_ELE_ALL-SLD-01-25_png.rf.c97ede60911cd3308ace7e6f4a528dd9.jpg"
    get_features(test_image)
    
    # Test 3: get one specific feature
    get_feature(test_image, "annotation_count")
    
    # Test 4: point in time - ask for features from yesterday (should return same values)
    get_features(test_image, as_of=datetime(2026, 7, 3, 12, 0, 0))
    
    # Test 5: point in time - ask for features from last year (should return nothing)
    get_features(test_image, as_of=datetime(2025, 1, 1, 0, 0, 0))