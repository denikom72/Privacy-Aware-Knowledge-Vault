import hashlib
import os
from fastapi import UploadFile
from typing import Tuple
import boto3
from botocore.exceptions import ClientError

S3_BUCKET = os.getenv("S3_BUCKET")
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
KMS_KEY_ARN = os.getenv("KMS_KEY_ARN")

s3_client = boto3.client("s3", region_name=AWS_REGION)

async def upload_file_to_s3(file: UploadFile, document_id: str) -> str:
    """
    Uploads a file to S3 with server-side encryption using KMS.
    """
    if not S3_BUCKET:
        print("S3_BUCKET environment variable not set. Using mock S3 upload.")
        return await _mock_upload_file_to_s3(file, document_id)

    try:
        s3_path = f"inbox/{document_id}/{file.filename}"
        extra_args = {"ServerSideEncryption": "aws:kms"}
        if KMS_KEY_ARN:
            extra_args["SSEKMSKeyId"] = KMS_KEY_ARN

        # Read file content in memory for upload
        file_content = await file.read()
        await file.seek(0) # Reset file pointer after reading

        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=s3_path,
            Body=file_content,
            **extra_args
        )
        print(f"File '{file.filename}' uploaded to S3: s3://{S3_BUCKET}/{s3_path}")
        return s3_path
    except ClientError as e:
        print(f"S3 Upload failed: {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred during S3 upload: {e}")
        return None

async def _mock_upload_file_to_s3(file: UploadFile, document_id: str) -> str:
    """
    Mocks uploading a file to S3 for local development/testing.
    """
    print(f"--- MOCK S3 UPLOAD ---")
    print(f"Bucket: {S3_BUCKET or 'privacyvault-documents-mock'}")
    s3_path = f"inbox/{document_id}/{file.filename}"
    mock_s3_path = f"/tmp/{S3_BUCKET or 'privacyvault-documents-mock'}/{s3_path}"
    os.makedirs(os.path.dirname(mock_s3_path), exist_ok=True)
    with open(mock_s3_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
        await file.seek(0) # Reset file pointer after reading
    print(f"File '{file.filename}' saved to mock S3 path: {mock_s3_path}")
    print(f"--- END MOCK S3 UPLOAD ---")
    return s3_path

async def calculate_checksum(file: UploadFile) -> str:
    """
    Calculates the SHA-256 checksum of a file.
    """
    sha256_hash = hashlib.sha256()
    # Read the file in chunks to handle large files efficiently
    for chunk in iter(lambda: file.file.read(4096), b""):
        sha256_hash.update(chunk)
    await file.seek(0) # Reset file pointer after reading
    return sha256_hash.hexdigest()