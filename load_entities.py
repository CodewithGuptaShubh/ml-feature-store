import json
import mysql.connector

# Connect to MySQL
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="feature_store"
)

cursor = conn.cursor()

# Load the COCO JSON file
with open(r"C:\Users\Harshita Gupta\Downloads\SLD ANNOTATION.v2-version-2.coco\train\_annotations.coco.json") as f:
    coco = json.load(f)

# Loop through each image and insert into entities table
for image in coco["images"]:
    cursor.execute("""
        INSERT INTO entities (entity_name, entity_type)
        VALUES (%s, %s)
    """, (image["file_name"], "image"))

conn.commit()
print(f"Successfully inserted {len(coco['images'])} images into entities table")

cursor.close()
conn.close()