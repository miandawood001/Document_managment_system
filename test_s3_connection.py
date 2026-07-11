"""
test_s3_connection.py
-----------------------
Run this once to check two things:
1. Are your AWS credentials valid at all?
2. Does the specific bucket in your .env actually exist and can you access it?

Run from project root:
    python test_s3_connection.py
"""

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, EndpointConnectionError

from app.config import settings

print(f"Region:      {settings.AWS_REGION}")
print(f"Bucket name: {settings.S3_BUCKET_NAME}")
print("-" * 40)

s3_client = boto3.client(
    "s3",
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    region_name=settings.AWS_REGION,
)

# --- Test 1: are the credentials valid at all? ---
try:
    response = s3_client.list_buckets()
    bucket_names = [b["Name"] for b in response["Buckets"]]
    print("✅ Credentials are VALID. Your AWS user can see these buckets:")
    for name in bucket_names:
        print(f"   - {name}")
except NoCredentialsError:
    print("❌ No credentials found. Check AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY in your .env")
    exit(1)
except ClientError as e:
    print(f"❌ Credentials were REJECTED by AWS. Error: {e}")
    exit(1)
except EndpointConnectionError as e:
    print(f"❌ Could not reach AWS at all (network/region issue). Error: {e}")
    exit(1)

print("-" * 40)

# --- Test 2: does YOUR specific bucket exist and can you access it? ---
if not settings.S3_BUCKET_NAME:
    print("⚠️  S3_BUCKET_NAME is empty in your .env — ask your team lead for the bucket name.")
    exit(1)

try:
    s3_client.head_bucket(Bucket=settings.S3_BUCKET_NAME)
    print(f"✅ Bucket '{settings.S3_BUCKET_NAME}' EXISTS and you can access it. You're ready to go.")
except ClientError as e:
    error_code = e.response["Error"]["Code"]
    if error_code == "404":
        print(f"❌ Bucket '{settings.S3_BUCKET_NAME}' does NOT exist (or is in a different region).")
    elif error_code == "403":
        print(f"❌ Bucket '{settings.S3_BUCKET_NAME}' exists, but your user does NOT have permission to access it.")
    else:
        print(f"❌ Unexpected error checking bucket: {e}")