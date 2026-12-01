from pymongo import ReturnDocument
from pymongo.collection import Collection


class EmployeeRepository:
    def __init__(self, collection: Collection):
        self.collection = collection

    def get_all(self):
        return list(self.collection.find({}, {"_id": 0}).sort("emp_id", 1))

    def get_by_id(self, emp_id: int):
        return self.collection.find_one({"emp_id": emp_id}, {"_id": 0})

    def add(self, employee: dict):
        self.collection.insert_one(employee.copy())
        return employee

    def update(self, emp_id: int, employee: dict):
        return self.collection.find_one_and_update(
            {"emp_id": emp_id},
            {"$set": employee},
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER,
        )

    def delete_by_id(self, emp_id: int):
        return self.collection.delete_one({"emp_id": emp_id}).deleted_count

    def delete_all(self):
        return self.collection.delete_many({}).deleted_count
