from io import BytesIO

from botocore.exceptions import ClientError
from minio.error import S3Error

from src.setup.minio import minio_client
from src.setup.s3 import s3_client
from src.setup.setting import settings

BUCKET_NAME = 'must-backend'


def upload_file_to_mino(file_path: str, decoded_file, content_type: str):
    try:
        minio_client.put_object(
            BUCKET_NAME,
            file_path,
            BytesIO(decoded_file),
            len(decoded_file),
            content_type=content_type
        )
        print(f"File uploaded successfully to {BUCKET_NAME}/{file_path}")
    except S3Error as e:
        print(f"Error uploading file: {e}")
        return False
    return True


def check_file_exists(file_path, delete=False):
    try:
        s3_client.head_object(Bucket=BUCKET_NAME, Key=file_path)
        print(f"File '{file_path}' exists in the bucket '{BUCKET_NAME}'. Deleting it...")
        if delete:
            s3_client.delete_object(Bucket=BUCKET_NAME, Key=file_path)
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            print(f"File '{file_path}' does not exist in the bucket '{BUCKET_NAME}'.")
        else:
            return False


def generate_file_url(file_path):
    file_url = s3_client.generate_presigned_url(
        'get_object',
        Params={'Bucket': BUCKET_NAME, 'Key': file_path},
        ExpiresIn=settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES
    )
    return file_url
