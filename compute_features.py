import json
import mysql.connector
from datetime import datetime

# Connect to MySQL
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="feature_store"
)
cursor = conn.cursor()

# Load COCO JSON
with open(r"C:\Users\Harshita Gupta\Downloads\SLD ANNOTATION.v2-version-2.coco\train\_annotations.coco.json") as f:
    coco = json.load(f)

# Build a lookup: coco_image_id -> our entity id in MySQL
cursor.execute("SELECT id, entity_name FROM entities")
entity_rows = cursor.fetchall()
entity_lookup = {name: eid for eid, name in entity_rows}

# Build category lookup: category_id -> category_name
category_lookup = {cat["id"]: cat["name"] for cat in coco["categories"]}

# Group annotations by image_id
annotations_by_image = {}
for ann in coco["annotations"]:
    img_id = ann["image_id"]
    if img_id not in annotations_by_image:
        annotations_by_image[img_id] = []
    annotations_by_image[img_id].append(ann)

# Get feature ids from registry
cursor.execute("SELECT id, feature_name FROM feature_registry")
feature_rows = cursor.fetchall()
feature_lookup = {name: fid for fid, name in feature_rows}

# Timestamp for valid_from - same for all values in this batch run
valid_from = datetime.now()

# Counter
inserted = 0

# Loop through each image
for image in coco["images"]:
    file_name = image["file_name"]
    
    # Skip if entity not found
    if file_name not in entity_lookup:
        continue
    
    entity_id = entity_lookup[file_name]
    width = image["width"]
    height = image["height"]
    
    # Get annotations for this image
    coco_image_id = image["id"]
    annotations = annotations_by_image.get(coco_image_id, [])
    annotation_count = len(annotations)
    
    # Compute class distribution
    class_dist = {}
    for ann in annotations:
        cat_name = category_lookup.get(ann["category_id"], "unknown")
        class_dist[cat_name] = class_dist.get(cat_name, 0) + 1
    
    # Compute annotation density
    area = width * height
    density = round((annotation_count / area) * 10000, 6) if area > 0 else 0

    # Prepare all feature values for this image
    features = [
        (entity_id, feature_lookup["annotation_count"], str(annotation_count)),
        (entity_id, feature_lookup["image_width"], str(width)),
        (entity_id, feature_lookup["image_height"], str(height)),
        (entity_id, feature_lookup["class_distribution"], str(class_dist)),
        (entity_id, feature_lookup["annotation_density"], str(density)),
    ]

    # Insert into feature_values
    for entity_id, feature_id, value in features:
        cursor.execute("""
            INSERT INTO feature_values 
                (entity_id, feature_id, feature_value, valid_from)
            VALUES (%s, %s, %s, %s)
        """, (entity_id, feature_id, value, valid_from))
    
    inserted += 1

conn.commit()
print(f"Successfully computed and inserted features for {inserted} images")
cursor.close()
conn.close()