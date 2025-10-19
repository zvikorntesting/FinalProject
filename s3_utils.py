import boto3
import os
import tempfile
from botocore.exceptions import ClientError
from config import cfg

s3 = boto3.client("s3", region_name=cfg.aws_region)

def download_s3_object(bucket: str, key: str) -> str:
    filename = os.path.basename(key)
    dest_path = os.path.join(tempfile.gettempdir(), filename)
    try:
        s3.download_file(bucket, key, dest_path)
    except ClientError as e:
        raise
    return dest_path
