"""
resume_parser.py
Handles: file text extraction (PDF/DOCX), and NLP-lite extraction of
skills, education, experience duration, and contact info using
regex + keyword matching against skills_data.py.

No spaCy/NLTK dependency is required so this runs anywhere pdfplumber
and python-docx are available.
"""

import re
import pdfplumber
import docx

from skills_data import ALL_SKILLS, SKILL_TO_CATEGORY, SECTION_HEADERS, \
    EMAIL_REGEX, PHONE_REGEX, DEGREE_KEYWORDS


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(filepath):
    text_chunks = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_chunks.append(page_text)
    return "\n".join(text_chunks)


def extract_text_from_docx(filepath):
    document = docx.Document(filepath)
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    # Also pull text out of any tables (common in resume templates)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text)
    return "\n".join(paragraphs)


def extract_text(filepath):
    lower = filepath.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(filepath)
    elif lower.endswith(".docx"):
        return extract_text_from_docx(filepath)
    else:
        raise ValueError("Unsupported file type. Please upload a PDF or DOCX file.")


# ---------------------------------------------------------------------------
# Section splitting
# ---------------------------------------------------------------------------

def split_into_sections(text):
    """
    Roughly splits resume text into labeled sections based on common
    headers. Returns a dict of section_name -> text block.
    Falls back to putting everything under 'full_text' as well.
    """
    lines = text.split("\n")
    sections = {"full_text": text}
    current_section = "header"
    buffer = []

    header_lookup = {}
    for section_name, headers in SECTION_HEADERS.items():
        for h in headers:
            header_lookup[h] = section_name

    for line in lines:
        clean = line.strip().lower().strip(":")
        matched_section = None
        if clean in header_lookup:
            matched_section = header_lookup[clean]
        else:
            # allow short lines like "WORK EXPERIENCE" with extra words
            for h, sec in header_lookup.items():
                if clean == h or (len(clean) < 40 and clean.startswith(h)):
                    matched_section = sec
                    break

        if matched_section:
            sections[current_section] = "\n".join(buffer).strip()
            current_section = matched_section
            buffer = []
        else:
            buffer.append(line)

    sections[current_section] = "\n".join(buffer).strip()
    return sections


# ---------------------------------------------------------------------------
# Field extraction
# ---------------------------------------------------------------------------

def extract_contact_info(text):
    email_match = re.search(EMAIL_REGEX, text)
    phone_match = re.search(PHONE_REGEX, text)
    return {
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
    }


def extract_skills(text):
    """
    Matches known skills from skills_data against the resume text.
    Uses word-boundary regex so e.g. 'r' or 'c' don't over-match.
    Returns a dict of category -> sorted list of skills found.
    """
    text_lower = text.lower()
    found = {}
    for skill in ALL_SKILLS:
        pattern = r"(?<![a-zA-Z0-9])" + re.escape(skill) + r"(?![a-zA-Z0-9])"
        if re.search(pattern, text_lower):
            category = SKILL_TO_CATEGORY[skill]
            found.setdefault(category, set()).add(skill)

    return {cat: sorted(skills) for cat, skills in found.items()}


def flatten_skills(skills_by_category):
    flat = set()
    for skills in skills_by_category.values():
        flat.update(skills)
    return flat


def extract_education(text):
    text_lower = text.lower()
    found_degrees = []
    for degree in DEGREE_KEYWORDS:
        if degree in text_lower:
            found_degrees.append(degree.strip("."))
    # Dedup while preserving a clean display list
    seen = set()
    result = []
    for d in found_degrees:
        if d not in seen:
            seen.add(d)
            result.append(d)
    return result


def extract_experience_years(text):
    """
    Looks for patterns like '3 years of experience', '5+ years', etc.
    Returns the max number found, or None if nothing matches.
    """
    pattern = r"(\d+)\+?\s*(?:years|yrs)\s*(?:of)?\s*experience"
    matches = re.findall(pattern, text.lower())
    if matches:
        return max(int(m) for m in matches)
    return None


def parse_resume(filepath):
    raw_text = extract_text(filepath)
    if not raw_text or not raw_text.strip():
        raise ValueError(
            "Couldn't extract any text from this file. "
            "It may be a scanned/image-based document."
        )

    sections = split_into_sections(raw_text)
    contact = extract_contact_info(raw_text)
    skills_by_category = extract_skills(raw_text)
    education = extract_education(raw_text)
    experience_years = extract_experience_years(raw_text)

    return {
        "raw_text": raw_text,
        "sections": sections,
        "email": contact["email"],
        "phone": contact["phone"],
        "skills_by_category": skills_by_category,
        "skills_flat": sorted(flatten_skills(skills_by_category)),
        "education": education,
        "experience_years": experience_years,
    }
