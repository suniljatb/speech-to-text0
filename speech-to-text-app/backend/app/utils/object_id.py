from datetime import date, datetime

from bson import ObjectId


def parse_object_id(value: str) -> ObjectId:
    return ObjectId(value)


def _serialize_value(value):
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_value(item) for key, item in value.items()}
    return value


def stringify_id(document: dict) -> dict:
    if not document:
        return document

    normalized = _serialize_value(document)
    if "_id" in normalized:
        normalized["id"] = normalized.pop("_id")
    return normalized
