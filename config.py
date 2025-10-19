from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Config:
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")
    s3_bucket: str = os.getenv("S3_BUCKET")
    sqs_queue_url: str = os.getenv("SQS_QUEUE_URL")
    kendra_index_id: str = os.getenv("KENDRA_INDEX_ID")
    claude_model_id: str = os.getenv("CLAUDE_MODEL_ID")

cfg = Config()

# Ensure required variables exist
required = ["s3_bucket", "sqs_queue_url", "kendra_index_id", "claude_model_id"]
for r in required:
    if getattr(cfg, r) is None:
        raise RuntimeError(f"Missing required env var: {r.upper()}")
