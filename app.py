from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from pydantic import ValidationError
from models import SurveySubmission, StoredSurveyRecord
from storage import append_json_line

app = Flask(__name__)
# Allow cross-origin requests so the static HTML can POST from localhost or file://
CORS(app, resources={r"/v1/*": {"origins": "*"}})

@app.route("/ping", methods=["GET"])
def ping():
    """Simple health check endpoint."""
    return jsonify({
        "status": "ok",
        "message": "API is alive",
        "utc_time": datetime.now(timezone.utc).isoformat()
    })

@app.route("/v1/survey", methods=["POST"])
def submit_survey():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "invalid_json", "detail": "Body must be application/json"}), 400

    try:
        submission = SurveySubmission(**payload)
    except ValidationError as ve:
        return jsonify({"error": "validation_error", "detail": ve.errors()}), 422

    # Hash PII fields
    pii_hashes = submission.hash_pii()
    
    # Generate submission_id if not provided
    submission_id = submission.generate_submission_id()
    if submission.submission_id:
        submission_id = submission.submission_id
    
    # Get user agent from request headers
    user_agent = request.headers.get("User-Agent", "")
    if submission.user_agent:
        user_agent = submission.user_agent

    record = StoredSurveyRecord(
        name=submission.name,
        email=submission.email,
        age=submission.age,
        consent=submission.consent,
        rating=submission.rating,
        comments=submission.comments,
        source=submission.source,
        user_agent=user_agent,
        submission_id=submission_id,
        received_at=datetime.now(timezone.utc),
        ip=request.headers.get("X-Forwarded-For", request.remote_addr or ""),
        email_hash=pii_hashes["email_hash"],
        age_hash=pii_hashes["age_hash"]
    )
    
    # Remove original PII from the record before storing
    record_dict = record.dict()
    record_dict.pop("email", None)
    record_dict.pop("age", None)
    
    append_json_line(record_dict)
    return jsonify({"status": "ok"}), 201

if __name__ == "__main__":
    app.run(port=0, debug=True)