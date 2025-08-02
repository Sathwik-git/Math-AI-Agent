import os

# Load environment variables or fallback
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", os.getenv("GOOGLE_API_KEY"))
QDRANT_PATH = "./local_qdrant"
COLLECTION_NAME = "math_questions"
JSON_PATH = "./data/dataset.json"
FEEDBACK_LOG_PATH = "./feedback_log.txt"
