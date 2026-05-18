import os
from abc import ABC, abstractmethod
from app.models import JsonDatabaseSchema

class IJsonDatabaseService(ABC):
    @abstractmethod
    async def read(self) -> JsonDatabaseSchema:
        pass

    @abstractmethod
    async def write(self, data: JsonDatabaseSchema) -> None:
        pass

class JsonDatabaseService(IJsonDatabaseService):
    def __init__(self, filepath: str = "db.json"):
        self.filepath = filepath

    async def read(self) -> JsonDatabaseSchema:
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                raw_data = f.read()
                if not raw_data.strip():
                    return JsonDatabaseSchema()
                return JsonDatabaseSchema.model_validate_json(raw_data)
        except FileNotFoundError:
            # If file does not exist, initialize with default empty schema
            default_schema = JsonDatabaseSchema()
            await self.write(default_schema)
            return default_schema

    async def write(self, data: JsonDatabaseSchema) -> None:
        # Atomic write using a temporary file
        temp_filepath = f"{self.filepath}.tmp"
        with open(temp_filepath, "w", encoding="utf-8") as f:
            # Convert Pydantic schema to formatted JSON string
            f.write(data.model_dump_json(indent=2))
        os.replace(temp_filepath, self.filepath)
