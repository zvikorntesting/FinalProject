import boto3
import json
from botocore.exceptions import ClientError
from config import cfg

def call_claude(prompt: str, model_id: str) -> str:
    bedrock = boto3.client("bedrock-runtime", region_name=cfg.aws_region)
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1000,
        "temperature": 0.2,
        # optional "system": "You are a concise assistant.",
        "messages": [
            {"role": "user", "content": [{"type": "text", "text": prompt}]}
        ]
    }

    try:
        resp = bedrock.invoke_model(modelId=model_id, body=json.dumps(body))
        payload = resp["body"].read() if hasattr(resp.get("body"), "read") else resp["body"]
        data = json.loads(payload)

        # Anthropic messages return a list of content blocks; join any text blocks.
        parts = data.get("content", [])
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        return text.strip()

    except ClientError as e:
        raise RuntimeError(f"Bedrock InvokeModel failed: {e.response.get('Error', {}).get('Message')}") from e
