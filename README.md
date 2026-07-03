# ML Feature Store

A general-purpose feature store for ML pipelines built with MySQL and Redis.
Solves training-serving skew by centralizing feature computation and storage
with point-in-time correctness.

## What problem does it solve?

When training ML models, features computed during training can differ from
features computed during live inference. This causes silent model degradation
called training-serving skew. This feature store provides a single source of
truth for all features, ensuring consistency across training and serving.

## Architecture
Raw Dataset (COCO JSON)
↓
Feature Computation (compute_features.py)
↓
Feature Registry + Offline Store (MySQL)
↓                    ↓
Point-in-time queries    Sync to Redis
(for training)           (for live inference)
↓                    ↓
Drift Monitoring        Fast Feature Serving

## Core Concepts

**Feature Registry**: Central catalog of all features with name, type and description.
Nothing enters the system without being registered first.

**Point-in-time correctness**: Features are stored with valid_from and valid_to
timestamps. When generating a training dataset, the system returns feature values
exactly as they existed at that moment, preventing data leakage.

**Dual storage**: MySQL for complete historical offline queries, Redis for
low-latency online serving during live inference.

**Drift monitoring**: Automatically compares feature distributions between
dataset versions and alerts when statistical shift exceeds a threshold.

## Tech Stack

- MySQL 8.0 (offline store)
- Redis (online store)
- Python 3.14

## Project Structure
ml-feature-store/
load_entities.py       # loads images from COCO JSON into MySQL
compute_features.py    # computes 5 features per image
feature_store.py       # Python functions for querying features
sync_to_redis.py       # syncs latest values to Redis
drift_monitor.py       # detects distribution shift between batches

## Setup

1. Install MySQL 8.0 and Redis
2. Install Python dependencies:
3. Create the database in MySQL Workbench:
```sql
CREATE DATABASE feature_store;
USE feature_store;
```
4. Create tables by running the schema in MySQL Workbench
5. Load your COCO dataset:

## Usage

```python
from feature_store import get_features, list_features

# See all available features
list_features()

# Get all features for an image at a specific point in time
features = get_features(
    entity_name="your_image.jpg",
    as_of="2026-07-03 15:07:31"
)

# Check for drift between dataset versions
python drift_monitor.py
```

## Test Case

Tested against SLD (Single Line Diagram) object detection dataset with:
- 333 images
- 1665 computed feature values
- 5 features: annotation_count, image_width, image_height,
  annotation_density, class_distribution

## Real World Inspiration

This project implements patterns used by:
- Uber's Michelangelo feature store
- Airbnb's Zipline
- Google's Feast

Built as a learning project to understand ML infrastructure and database
engineering concepts hands-on.