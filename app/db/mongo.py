from pymongo import MongoClient
from app.config import settings

client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=3000)
mongo_db = client[settings.MONGO_DB_NAME]

def get_mongo_db(): 
    return mongo_db

