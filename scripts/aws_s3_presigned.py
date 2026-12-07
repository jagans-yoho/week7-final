from datetime import datetime, timedelta, timezone
import os
import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "yoho-week7-private-docs-jagan")
REGION = os.getenv("AWS_REGION", "ap-south-1")
OBJECT_KEY = "tenants/1/alpha_policy_1.txt"


def upload_and_generate_presigned_url():
  sample_content = b"Tenant A Confidential Document stored in Private S3 Bucket"
  try:
    s3 = boto3.client("s3", region_name=REGION)
    s3.put_object(Bucket=BUCKET_NAME, Key=OBJECT_KEY, Body=sample_content)
    url = s3.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": BUCKET_NAME, "Key": OBJECT_KEY},
        ExpiresIn=600,  # 10 minutes
    )
    print(f"[AWS S3 LIVE] Uploaded s3://{BUCKET_NAME}/{OBJECT_KEY}")
    print(f"[AWS S3 LIVE] 10-min Presigned URL:\n{url}")
  except (NoCredentialsError, ClientError, BotoCoreError) as exc:
    expires_ts = int((datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp())
    simulated_url = (
        f"https://{BUCKET_NAME}.s3.{REGION}.amazonaws.com/{OBJECT_KEY}"
        f"?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Expires=600&X-Amz-Date={expires_ts}&X-Amz-Signature=simulated_sig"
    )
    print(f"[LOCAL SIMULATION - No AWS Credentials Detected: {type(exc).__name__}]")
    print(f"Simulated Private S3 Upload -> s3://{BUCKET_NAME}/{OBJECT_KEY}")
    print(f"Simulated 10-min Presigned URL (ExpiresIn=600s):\n{simulated_url}")


if __name__ == "__main__":
  upload_and_generate_presigned_url()