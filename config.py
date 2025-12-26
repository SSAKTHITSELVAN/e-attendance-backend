# backend/config.py
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    MONGODB_URI: str = "mongodb+srv://product:0.00@electricaldb.cm1jokr.mongodb.net/?appName=electricaldb"
    DATABASE_NAME: str = "attendance_management"
    SECRET_KEY: str = "your-secret-key-change-in-production"
    
    class Config:
        env_file = ".env"

settings = Settings()

# MongoDB Connection
client = MongoClient(settings.MONGODB_URI, server_api=ServerApi('1'))
db = client[settings.DATABASE_NAME]

# Collections
owners_collection = db["owners"]
employees_collection = db["employees"]
projects_collection = db["projects"]
attendance_collection = db["attendance"]
work_images_collection = db["work_images"]

# Test connection
try:
    client.admin.command('ping')
    print("✅ Successfully connected to MongoDB!")
except Exception as e:
    print(f"❌ MongoDB connection error: {e}")