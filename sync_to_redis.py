import redis
import mysql.connector

# Connect to Redis
r = redis.Redis(host='localhost', port=6379, decode_responses=True, protocol=2)

# Connect to MySQL
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="feature_store"
)
cursor = conn.cursor()

# Fetch all latest feature values from MySQL
cursor.execute("""
    SELECT 
        e.entity_name,
        fr.feature_name,
        fv.feature_value
    FROM feature_values fv
    JOIN entities e ON fv.entity_id = e.id
    JOIN feature_registry fr ON fv.feature_id = fr.id
    WHERE fv.valid_to IS NULL
""")

rows = cursor.fetchall()

# Push each value into Redis
count = 0
for entity_name, feature_name, feature_value in rows:
    key = f"features:{entity_name}:{feature_name}"
    r.set(key, feature_value)
    count += 1

print(f"Successfully synced {count} feature values to Redis")

cursor.close()
conn.close()