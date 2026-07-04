from minio import Minio
from src.setup.setting import settings

# Create a MinIO client instance (shared by the identity/HR and hospital-ops domains)
minio_client = Minio(
    settings.MINIO_HOST,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=False
)
