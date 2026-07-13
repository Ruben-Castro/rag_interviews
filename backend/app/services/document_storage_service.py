from typing import Any, cast

from app.domain.interfaces import ObjectStorage


class DocumentStorageService:
    def __init__(self, storage: ObjectStorage) -> None:
        self.storage = storage

    def upload(self, path: str, data: bytes) -> None:
        self.storage.upload(path, data, "application/pdf")

    def download(self, path: str) -> bytes:
        return self.storage.download(path)

    def delete(self, path: str) -> None:
        self.storage.delete(path)


class SupabaseObjectStorage:
    def __init__(self, client: Any, bucket: str) -> None:
        self.bucket = client.storage.from_(bucket)

    def upload(self, path: str, data: bytes, content_type: str) -> None:
        self.bucket.upload(path, data, {"content-type": content_type, "upsert": "false"})

    def download(self, path: str) -> bytes:
        return cast(bytes, self.bucket.download(path))

    def delete(self, path: str) -> None:
        self.bucket.remove([path])
