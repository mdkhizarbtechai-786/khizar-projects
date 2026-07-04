"""
ats_engine.py
Computes an ATS-style compatibility score between a resume and a job
description using two signals, blended together:

  1. Keyword/skill overlap (matched skills vs required skills) — this is
     what most real ATS keyword scanners actually do.
  2. TF-IDF cosine similarity between the full texts — captures broader
     semantic/topical overlap beyond the fixed skills list.

Final score = weighted blend, 0-100.
"""

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from skills_data import ALL_SKILLS, SKILL_TO_CATEGORY

KEYWORD_WEIGHT = 0.65
SIMILARITY_WEIGHT = 0.35


def extract_skills_from_jd(jd_text):
    """Same skill-matching logic as resume_parser, applied to a JD."""
    text_lower = jd_text.lower()
    found = set()
    for skill in ALL_SKILLS:
        pattern = r"(?<![a-zA-Z0-9])" + re.escape(skill) + r"(?![a-zA-Z0-9])"
        if re.search(pattern, text_lower):
            found.add(skill)
    return found


def compute_tfidf_similarity(resume_text, jd_text):
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
        score = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return round(float(score) * 100, 2)
    except ValueError:
        # Happens if text is empty after stopword removal
        return 0.0


def compute_ats_score(resume_text, resume_skills_flat, jd_text):
    jd_skills = extract_skills_from_jd(jd_text)
    resume_skills = set(resume_skills_flat)

    matched_skills = sorted(resume_skills & jd_skills)
    missing_skills = sorted(jd_skills - resume_skills)

    keyword_score = (
        (len(matched_skills) / len(jd_skills)) * 100 if jd_skills else 0.0
    )
    similarity_score = compute_tfidf_similarity(resume_text, jd_text)

    final_score = round(
        keyword_score * KEYWORD_WEIGHT + similarity_score * SIMILARITY_WEIGHT, 1
    )
    final_score = max(0.0, min(100.0, final_score))

    if final_score >= 80:
        verdict = "Excellent Match"
    elif final_score >= 60:
        verdict = "Good Match"
    elif final_score >= 40:
        verdict = "Fair Match — some gaps to address"
    else:
        verdict = "Weak Match — significant gaps"

    return {
        "final_score": final_score,
        "keyword_score": round(keyword_score, 1),
        "similarity_score": similarity_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "jd_skill_count": len(jd_skills),
        "verdict": verdict,
    }


def recommend_job_roles(resume_skills_flat):
    """
    Very lightweight role recommender: scores a small set of common
    role profiles against the candidate's extracted skills and returns
    the best matches. Extend ROLE_PROFILES to broaden coverage.
    """
    ROLE_PROFILES = {
        "Backend Developer": ["python", "java", "flask", "django", "sql",
                               "mysql", "postgresql", "rest api", "docker"],
        "Frontend Developer": ["javascript", "react", "html", "css",
                                "typescript", "vue", "angular", "tailwind css"],
        "Full Stack Developer": ["javascript", "react", "node.js", "python",
                                  "flask", "sql", "mongodb", "rest api"],
        "Data Scientist": ["python", "pandas", "numpy", "machine learning",
                            "scikit-learn", "data analysis", "statistics"],
        "ML / NLP Engineer": ["python", "nlp", "machine learning",
                               "tensorflow", "pytorch", "spacy", "nltk"],
        "DevOps Engineer": ["docker", "kubernetes", "aws", "ci/cd",
                             "jenkins", "terraform", "linux"],
        "Data Analyst": ["sql", "power bi", "tableau", "excel", "python",
                          "data visualization", "statistics"],
    }

    resume_skills = set(resume_skills_flat)
    scored_roles = []
    for role, required in ROLE_PROFILES.items():
        required_set = set(required)
        overlap = resume_skills & required_set
        if not required_set:
            continue
        match_pct = round((len(overlap) / len(required_set)) * 100, 1)
        if match_pct > 0:
            scored_roles.append({
                "role": role,
                "match_pct": match_pct,
                "matched_skills": sorted(overlap),
                "missing_skills": sorted(required_set - overlap),
            })

    scored_roles.sort(key=lambda r: r["match_pct"], reverse=True)
    return scored_roles[:5]
