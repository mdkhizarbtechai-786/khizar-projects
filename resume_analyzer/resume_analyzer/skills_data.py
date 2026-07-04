"""
Master skills database used for keyword extraction and matching.
Organized by category so we can also show skill-gap analysis by area.
Extend these lists any time to widen detection coverage.
"""

SKILLS_DB = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c++", "c#", "c",
        "go", "golang", "rust", "ruby", "php", "swift", "kotlin", "scala",
        "r", "matlab", "perl", "dart", "sql", "bash", "shell scripting"
    ],
    "Web Development": [
        "flask", "django", "fastapi", "react", "angular", "vue", "vue.js",
        "node.js", "nodejs", "express", "express.js", "next.js", "html",
        "css", "sass", "bootstrap", "tailwind", "tailwind css", "jquery",
        "rest api", "restful api", "graphql", "webpack"
    ],
    "Databases": [
        "mysql", "postgresql", "postgres", "mongodb", "sqlite", "oracle",
        "redis", "cassandra", "dynamodb", "mariadb", "elasticsearch",
        "firebase", "sql server", "nosql"
    ],
    "Data Science & ML": [
        "machine learning", "deep learning", "nlp", "natural language processing",
        "computer vision", "pandas", "numpy", "scikit-learn", "sklearn",
        "tensorflow", "pytorch", "keras", "opencv", "data analysis",
        "data visualization", "matplotlib", "seaborn", "power bi", "tableau",
        "statistics", "spacy", "nltk", "llm", "generative ai", "artificial intelligence"
    ],
    "Cloud & DevOps": [
        "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
        "jenkins", "ci/cd", "terraform", "ansible", "linux", "nginx",
        "git", "github", "gitlab", "devops", "microservices"
    ],
    "Tools & Practices": [
        "agile", "scrum", "jira", "postman", "swagger", "unit testing",
        "pytest", "junit", "tdd", "object oriented programming", "oop",
        "system design", "data structures", "algorithms"
    ],
    "Soft Skills": [
        "leadership", "communication", "teamwork", "problem solving",
        "project management", "time management", "collaboration",
        "critical thinking", "adaptability", "mentoring"
    ],
}

# Flattened lookup: lowercase skill -> category
SKILL_TO_CATEGORY = {
    skill: category
    for category, skills in SKILLS_DB.items()
    for skill in skills
}

ALL_SKILLS = sorted(SKILL_TO_CATEGORY.keys(), key=len, reverse=True)

# Common section headers used to split resume text into sections
SECTION_HEADERS = {
    "education": ["education", "academic background", "qualifications"],
    "experience": ["experience", "work experience", "employment history",
                   "professional experience", "work history"],
    "skills": ["skills", "technical skills", "core competencies", "key skills"],
    "projects": ["projects", "personal projects", "academic projects"],
    "certifications": ["certifications", "certificates", "licenses"],
}

EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
PHONE_REGEX = r"(\+?\d{1,3}[-.\s]?)?\(?\d{3,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}"

DEGREE_KEYWORDS = [
    "bachelor", "b.tech", "btech", "b.e", "be ", "b.sc", "bsc",
    "master", "m.tech", "mtech", "m.e", "msc", "m.sc", "mba", "mca",
    "phd", "ph.d", "doctorate", "associate degree", "diploma", "b.com", "bca"
]
