import csv
import json
import time
import os
from config import cfg
from s3_utils import download_s3_object
from chunking import simple_chunk_text
from kendra_utils import kendra_index_document
import boto3

sqs = boto3.client("sqs", region_name="us-east-1")

def handle_s3_event(record):
    body = record.get("Body")
    try:
        msg = json.loads(body)
    except Exception:
        msg = record

    if "Records" in msg:
        for r in msg["Records"]:
            s3_info = r.get("s3", {})
            bucket = s3_info.get("bucket", {}).get("name")
            key = s3_info.get("object", {}).get("key")
            if bucket and key:
                process_s3_object(bucket, key)
    else:
        kv = msg.get("s3")
        if kv:
            bucket = kv.get("bucket", {}).get("name")
            key = kv.get("object", {}).get("key")
            if bucket and key:
                process_s3_object(bucket, key)

def extract_text_local(path: str) -> str:
    """
    Extract text from CSV file.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        text_chunks = []
        try:
            with open(path, newline='', encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    text_chunks.append("\t".join(row))
            return "\n".join(text_chunks)
        except Exception as e:
            print("Failed to read CSV:", e)
            return ""


def process_s3_object(bucket: str, key: str):
    print(f"Processing s3://{bucket}/{key}")
    local_path = download_s3_object(bucket, key)
    text = extract_text_local(local_path)
    if not text:
        print("No text extracted; skipping")
        return
    chunks = simple_chunk_text(text, max_chars=1800, overlap=200)
    documents = []
    for i, c in enumerate(chunks):
        doc_id = f"{os.path.basename(key)}::chunk::{i}"
        title = f"{os.path.basename(key)} - chunk {i}"
        documents.append({
            "Id": doc_id,
            "Title": title,
            "Blob": c.encode("utf-8")
        })
    try:
        print("Indexing...")
        kendra_index_document(cfg.kendra_index_id, documents)
        print(f"Indexed {len(documents)} chunks from {key}")
    except Exception as e:
        print("Error indexing documents:", e)

def poll_sqs_forever(poll_interval_seconds: int = 5):
    print("Starting SQS poller")
    while True:
        try:
            resp = sqs.receive_message(
                QueueUrl=cfg.sqs_queue_url,
                MaxNumberOfMessages=5,
                WaitTimeSeconds=20,
                VisibilityTimeout=60
            )
            msgs = resp.get("Messages", [])
            if not msgs:
                time.sleep(poll_interval_seconds)
                continue
            for m in msgs:
                try:
                    handle_s3_event(m)
                except Exception as e:
                    print("Failed to handle message:", e)
                try:
                    sqs.delete_message(QueueUrl=cfg.sqs_queue_url, ReceiptHandle=m["ReceiptHandle"])
                except Exception as e:
                    print("Failed to delete message:", e)
        except Exception as e:
            print("SQS receive error:", e)
            time.sleep(5)

if __name__ == "__main__":
    poll_sqs_forever()
