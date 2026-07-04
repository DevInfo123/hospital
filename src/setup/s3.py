import boto3
from botocore.exceptions import NoCredentialsError, PartialCredentialsError

from src.setup.setting import settings

try:
    # boto3 client against the same MinIO endpoint (used for presigned URLs
    # and existence checks that the `minio` SDK client doesn't cover)
    s3_client = boto3.client(
        's3',
        endpoint_url=f"http://{settings.MINIO_HOST}",
        aws_access_key_id=settings.MINIO_ACCESS_KEY,
        aws_secret_access_key=settings.MINIO_SECRET_KEY
    )
except (NoCredentialsError, PartialCredentialsError):
    print("Error: Invalid credentials for MinIO.")
except Exception as e:
    print(f"An error occurred: {e}")
