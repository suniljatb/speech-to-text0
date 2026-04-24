import os
import uuid
import shutil
from pathlib import Path

import boto3
from fastapi import UploadFile

from app.config import get_settings

settings = get_settings()


class StorageService:
    def __init__(self) -> None:
        self.provider = settings.storage_provider.lower()
        self.local_path = Path(settings.storage_local_path)
        self.local_path.mkdir(parents=True, exist_ok=True)
        self.s3 = None
        if self.provider == "s3":
            self.s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )

    def save_bytes(self, data: bytes, filename: str) -> str:
        unique_name = f"{uuid.uuid4()}-{filename}"
        local_file = self.local_path / unique_name
        local_file.write_bytes(data)
        if self.provider == "s3" and settings.aws_s3_bucket:
            self.s3.upload_file(str(local_file), settings.aws_s3_bucket, unique_name)
        return str(local_file)

    def save_upload_file(self, upload_file: UploadFile) -> str:
        unique_name = f"{uuid.uuid4()}-{upload_file.filename}"
        local_file = self.local_path / unique_name
        upload_file.file.seek(0)
        with local_file.open("wb") as destination:
            shutil.copyfileobj(upload_file.file, destination, length=1024 * 1024)
        if self.provider == "s3" and settings.aws_s3_bucket:
            self.s3.upload_file(str(local_file), settings.aws_s3_bucket, unique_name)
        return str(local_file)

    def read_bytes(self, path: str) -> bytes:
        if self.provider == "s3" and settings.aws_s3_bucket:
            key = os.path.basename(path)
            response = self.s3.get_object(Bucket=settings.aws_s3_bucket, Key=key)
            return response["Body"].read()
        return Path(path).read_bytes()

    def delete(self, path: str) -> None:
        try:
            Path(path).unlink(missing_ok=True)
        except TypeError:
            if Path(path).exists():
                Path(path).unlink()
        if self.provider == "s3" and settings.aws_s3_bucket:
            key = os.path.basename(path)
            self.s3.delete_object(Bucket=settings.aws_s3_bucket, Key=key)


storage_service = StorageService()
