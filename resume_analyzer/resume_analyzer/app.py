"""
app.py — AI Resume Analyzer
Flask backend tying together resume_parser, ats_engine, and database.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

import os
import uuid
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash, abort

from resume_parser import parse_resume
from ats_engine import compute_ats_score, recommend_job_roles
import database

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx"}
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
database.init_db()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    recent = database.get_recent_analyses(limit=5)
    return render_template("index.html", recent=recent)


@app.route("/analyze", methods=["POST"])
def analyze():
    resume_file = request.files.get("resume")
    job_description = request.form.get("job_description", "").strip()

    if not resume_file or resume_file.filename == "":
        flash("Please choose a resume file (PDF or DOCX).", "error")
        return redirect(url_for("index"))

    if not allowed_file(resume_file.filename):
        flash("Unsupported file type. Please upload a PDF or DOCX.", "error")
        return redirect(url_for("index"))

    if not job_description:
        flash("Please paste a job description to compare against.", "error")
        return redirect(url_for("index"))

    safe_name = secure_filename(resume_file.filename)
    unique_name = f"{uuid.uuid4().hex}_{safe_name}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    resume_file.save(filepath)

    try:
        parsed = parse_resume(filepath)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("index"))
    finally:
        # Don't keep uploaded resumes on disk longer than needed
        if os.path.exists(filepath):
            os.remove(filepath)

    ats_result = compute_ats_score(
        parsed["raw_text"], parsed["skills_flat"], job_description
    )
    recommended_roles = recommend_job_roles(parsed["skills_flat"])

    analysis_id = database.save_analysis({
        "filename": safe_name,
        "email": parsed["email"],
        "phone": parsed["phone"],
        "resume_text": parsed["raw_text"],
        "job_description": job_description,
        "skills_by_category": parsed["skills_by_category"],
        "education": parsed["education"],
        "experience_years": parsed["experience_years"],
        "ats_score": ats_result["final_score"],
        "matched_skills": ats_result["matched_skills"],
        "missing_skills": ats_result["missing_skills"],
        "recommended_roles": recommended_roles,
    })

    return redirect(url_for("result", analysis_id=analysis_id))


@app.route("/result/<int:analysis_id>")
def result(analysis_id):
    record = database.get_analysis(analysis_id)
    if not record:
        abort(404)

    import json
    context = {
        "record": record,
        "skills_by_category": json.loads(record["skills_json"]),
        "education": json.loads(record["education_json"]),
        "matched_skills": json.loads(record["matched_skills_json"]),
        "missing_skills": json.loads(record["missing_skills_json"]),
        "recommended_roles": json.loads(record["recommended_roles_json"]),
    }
    return render_template("result.html", **context)


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(413)
def too_large(e):
    flash("File too large. Max size is 5 MB.", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
