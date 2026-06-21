import os
import hashlib
import aiofiles
from typing import Optional, Tuple
from datetime import datetime
from app.core.config import settings


class ObjectStorageService:
    def __init__(self):
        self.base_path = settings.OBJECT_STORAGE_PATH
        os.makedirs(self.base_path, exist_ok=True)

    def _get_file_path(self, key: str) -> str:
        file_path = os.path.join(self.base_path, key)
        dir_path = os.path.dirname(file_path)
        os.makedirs(dir_path, exist_ok=True)
        return file_path

    @staticmethod
    def generate_key(prefix: str = "", file_ext: str = "") -> str:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        import uuid
        unique_id = uuid.uuid4().hex[:12]
        prefix_part = f"{prefix}/" if prefix else ""
        ext_part = f".{file_ext}" if file_ext else ""
        return f"{prefix_part}{timestamp}_{unique_id}{ext_part}"

    @staticmethod
    async def compute_sha256(file_content: bytes) -> str:
        sha256_hash = hashlib.sha256()
        sha256_hash.update(file_content)
        return sha256_hash.hexdigest()

    @staticmethod
    async def compute_sha256_from_file(file_path: str) -> str:
        sha256_hash = hashlib.sha256()
        async with aiofiles.open(file_path, "rb") as f:
            while True:
                chunk = await f.read(8192)
                if not chunk:
                    break
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    async def upload_file(self, key: str, file_content: bytes) -> Tuple[str, int]:
        file_path = self._get_file_path(key)
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(file_content)
        file_size = len(file_content)
        file_hash = await self.compute_sha256(file_content)
        return file_hash, file_size

    async def upload_file_from_path(self, key: str, source_path: str) -> Tuple[str, int]:
        file_path = self._get_file_path(key)
        file_hash = await self.compute_sha256_from_file(source_path)
        file_size = os.path.getsize(source_path)
        import shutil
        shutil.copy2(source_path, file_path)
        return file_hash, file_size

    async def download_file(self, key: str) -> Optional[bytes]:
        file_path = self._get_file_path(key)
        if not os.path.exists(file_path):
            return None
        async with aiofiles.open(file_path, "rb") as f:
            return await f.read()

    async def file_exists(self, key: str) -> bool:
        file_path = self._get_file_path(key)
        return os.path.exists(file_path)

    async def delete_file(self, key: str) -> bool:
        file_path = self._get_file_path(key)
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False

    async def get_file_size(self, key: str) -> Optional[int]:
        file_path = self._get_file_path(key)
        if os.path.exists(file_path):
            return os.path.getsize(file_path)
        return None

    def get_local_path(self, key: str) -> str:
        return self._get_file_path(key)


object_storage = ObjectStorageService()
