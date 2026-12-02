
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")

db = client["employee_management"]

employee_collection = db["employees"]
