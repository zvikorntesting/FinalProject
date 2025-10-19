from flask import Flask, request, jsonify, render_template, redirect, url_for
import boto3
import os
from kendra_utils import kendra_query
from bedrock_utils import call_claude
from werkzeug.utils import secure_filename
from config import cfg

app = Flask(__name__)
s3_client = boto3.client("s3", region_name=cfg.aws_region)

ALLOWED_EXTENSIONS = {"csv", "txt"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return render_template("index.html", upload_message="No file selected.")
    file = request.files["file"]
    if file.filename == "" or not allowed_file(file.filename):
        return render_template("index.html", upload_message="Invalid file.")

    filename = secure_filename(file.filename)
    s3_key = f"user_uploads/{filename}"
    try:
        s3_client.upload_fileobj(file, cfg.s3_bucket, s3_key)
    except Exception as e:
        return render_template("index.html", upload_message=f"Upload failed: {e}")

    return render_template("index.html", upload_message=f"File uploaded successfully to s3://{cfg.s3_bucket}/{s3_key}")

@app.route("/ask", methods=["POST"])
def ask():
    data = request.json or {}
    question = data.get("question") or data.get("q")
    if not question:
        return jsonify({"error": "missing 'question' field"}), 400

    # Retrieve Kendra context
    hits = kendra_query(question, size=5)
    context = "\n".join([f"Title: {h.get('title')}\nExcerpt: {h.get('excerpt')}\n---" for h in hits])

    # Build prompt for Claude
    prompt = f"""You are Claude via Bedrock. Answer the following question concisely using the provided context. 
Only return the direct answer with explanation; do NOT provide sources, or add commentary.

CONTEXT:
{context}

QUESTION:
{question}

Answer only in plain text, without JSON, without extra explanation..
"""
    try:
        resp_text = call_claude(prompt, cfg.claude_model_id)
        import json
        try:
            parsed = json.loads(resp_text)
            answer = parsed.get("answer", resp_text)
            sources = parsed.get("sources", [])
        except Exception:
            answer = resp_text
            sources = []
        return jsonify({"answer": answer, "sources": sources, "kendra_context": context})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=True, use_reloader=False)