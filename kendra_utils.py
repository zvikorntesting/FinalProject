import boto3
from botocore.exceptions import ClientError
from config import cfg

kendra = boto3.client("kendra", region_name=cfg.aws_region)

def kendra_query(text: str, size: int = 5):
    try:
        resp = kendra.query(IndexId=cfg.kendra_index_id, QueryText=text, PageSize=size)
    except ClientError as e:
        raise

    hits = []
    for item in resp.get("ResultItems", []):
        title = item.get("DocumentTitle", {}).get("Text")
        excerpt = item.get("DocumentExcerpt", {}).get("Text")
        uri = item.get("DocumentURI")
        score = item.get("ScoreAttributes", {}).get("ScoreConfidence")
        hits.append({
            "title": title,
            "excerpt": excerpt,
            "uri": uri,
            "score": score
        })
    return hits

def kendra_index_document(index_id: str, documents: list):
    """
        Index multiple documents in Kendra in one batch.

        documents: list of dicts with keys:
            - Id
            - Title
            - Blob (bytes)
        """
    try:
        resp = kendra.batch_put_document(
            IndexId=index_id,
            Documents=documents
        )
    except ClientError as e:
        print("Kendra batch_put_document failed:", e)
        raise

    # Check for partial failures
    if 'FailedDocuments' in resp and resp['FailedDocuments']:
        for failed in resp['FailedDocuments']:
            print(f"Failed doc {failed['Id']}: {failed.get('ErrorMessage')}")
    return resp
