"""
services/parser.py - Resume text extraction and parsing.
"""
import re

import fitz
from docx import Document


# Common resume skill aliases. Keys are searched in the resume, values are the
# canonical labels stored for matching and display.
SKILL_MAP = {
    "python": "Python",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "java": "Java",
    "react": "React",
    "react.js": "React",
    "reactjs": "React",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "sql": "SQL",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mongodb": "MongoDB",
    "database": "Database",
    "dbms": "DBMS",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "flask": "Flask",
    "django": "Django",
    "fastapi": "FastAPI",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "artificial intelligence": "AI/ML",
    "ai": "AI/ML",
    "ai/ml": "AI/ML",
    "data analysis": "Data Analysis",
    "data analytics": "Data Analysis",
    "data science": "Data Science",
    "deep learning": "Deep Learning",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "git": "Git",
    "github": "GitHub",
    "linux": "Linux",
    "c": "C",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    ".net": ".NET",
    "php": "PHP",
    "r": "R",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "power bi": "Power BI",
    "tableau": "Tableau",
    "firebase": "Firebase",
    "bootstrap": "Bootstrap",
    "agile": "Agile",
    "rest api": "REST API",
    "restful api": "REST API",
    "api": "API",
    "oops": "OOP",
    "oop": "OOP",
    "object oriented programming": "OOP",
    "dsa": "DSA",
    "data structures": "DSA",
    "algorithms": "Algorithms",
}


def extract_text_from_pdf(file_path: str) -> str:
    """Extract raw text from a PDF using PyMuPDF."""
    pages = []
    try:
        with fitz.open(file_path) as doc:
            for page in doc:
                pages.append(page.get_text("text", sort=True))
    except Exception as e:
        print(f"[Parser] PDF extraction error: {e}")
    return _normalize_resume_text("\n".join(pages))


def extract_text_from_docx(file_path: str) -> str:
    """Extract raw text from a DOCX file, including paragraphs and tables."""
    parts = []
    try:
        doc = Document(file_path)
        for para in doc.paragraphs:
            parts.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
    except Exception as e:
        print(f"[Parser] DOCX extraction error: {e}")
    return _normalize_resume_text("\n".join(parts))


def extract_name(text: str) -> str:
    """
    Extract a likely person name from the top of the resume.
    Filters out section headings, contact rows, and generic resume text.
    """
    skip_words = {
        "summary", "profile", "objective", "experience", "education",
        "skills", "overview", "about", "focus", "introduction", "career",
        "professional", "executive", "background", "highlights", "statement",
        "curriculum", "vitae", "resume", "contact", "personal", "detail",
        "information", "technical", "core", "competencies", "qualification",
        "creative", "challenging", "environment", "motivated", "dynamic",
        "passionate", "dedicated", "seeking", "position", "opportunity",
        "enthusiastic", "results", "driven", "oriented", "experienced",
        "accomplished", "skilled", "certified", "licensed", "authorized",
    }

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:30]:
        line = re.split(r"\s{2,}|\||,| - ", line)[0].strip()
        if any(skip in line.lower() for skip in skip_words):
            continue
        if any(char.isdigit() for char in line):
            continue
        if any(token in line.lower() for token in ["@", "http", "www.", ".com", ".in"]):
            continue

        words = line.split()
        if not (2 <= len(words) <= 4):
            continue
        if not line[0].isupper():
            continue
        if not all(w[0].isupper() for w in words if len(w) > 1):
            continue
        if re.search(r"[^a-zA-Z\s.\-']", line):
            continue
        return line.strip()

    return "Unknown"


def fallback_name_from_text_or_email(text: str, email: str) -> str:
    linkedin_match = re.search(r"linkedin\.com/in/([a-zA-Z0-9\-]+)", text, re.IGNORECASE)
    if linkedin_match:
        slug = re.sub(r"-[0-9a-fA-F]+$|-[0-9]+$", "", linkedin_match.group(1))
        parts = [p.capitalize() for p in slug.split("-") if p]
        if len(parts) >= 2:
            return " ".join(parts)

    github_match = re.search(r"github\.com/([a-zA-Z0-9\-]+)", text, re.IGNORECASE)
    if github_match:
        slug = github_match.group(1)
        parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)", slug)
        if len(parts) >= 2:
            return " ".join(p.capitalize() for p in parts)
        subparts = slug.split("-")
        if len(subparts) >= 2:
            return " ".join(p.capitalize() for p in subparts)

    if email:
        username = email.split("@")[0]
        username = re.sub(r"[0-9._\-]+", " ", username).strip()
        parts = [p.capitalize() for p in username.split() if len(p) > 1]
        if parts:
            return " ".join(parts)

    return "Unknown"


def parse_resume(text: str, additional_skills: list = None) -> dict:
    """
    Parse raw resume text and extract structured fields.
    Returns: name, email, phone, skills, education, experience.
    """
    text = _normalize_resume_text(text)
    email = _extract_email(text)
    name = extract_name(text)
    if name == "Unknown":
        name = fallback_name_from_text_or_email(text, email)

    return {
        "name": name,
        "email": email,
        "phone": _extract_phone(text),
        "skills": _extract_skills(text, additional_skills),
        "education": _extract_education(text),
        "experience": _extract_experience(text),
    }


def _normalize_resume_text(text: str) -> str:
    text = text or ""
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_email(text: str) -> str:
    match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0).lower() if match else None


def _extract_phone(text: str) -> str:
    patterns = [
        r"(?:\+91[\s\-]?)?[6-9]\d{4}[\s\-]?\d{5}",
        r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3}\)?[\s\-]?)\d{3}[\s\-]?\d{4}",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return re.sub(r"\s+", " ", match.group(0)).strip()
    return None


def _extract_skills(text: str, additional_skills: list = None) -> list:
    text_lower = text.lower()
    found = set()

    for skill_key, display_name in SKILL_MAP.items():
        if re.search(_skill_pattern(skill_key), text_lower):
            found.add(display_name)

    for skill in additional_skills or []:
        skill_clean = str(skill).strip()
        if not skill_clean:
            continue
        if re.search(_skill_pattern(skill_clean.lower()), text_lower):
            found.add(skill_clean)

    if found.intersection({"SQL", "MySQL", "PostgreSQL", "MongoDB", "DBMS"}):
        found.add("Database")

    return sorted(found, key=str.lower)


def _skill_pattern(skill: str) -> str:
    escaped = re.escape(skill.lower())
    if skill.lower() in {"c", "r", "js", "ai", "ml"}:
        return rf"(?<![a-z0-9.+/#]){escaped}(?![a-z0-9.+/#])"
    # Works for skills containing non-word chars such as C++, C#, .NET, Node.js.
    return rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"


def _extract_education(text: str) -> str:
    strong_degree_patterns = [
        r"\bb\.?\s*tech\b", r"\bb\.e\.?\b", r"\bb\.?\s*sc\b",
        r"\bm\.?\s*tech\b", r"\bm\.?\s*sc\b", r"\bmba\b", r"\bph\.?d\b",
        r"\bbachelor(?:s)?\b", r"\bmaster(?:s)?\b", r"\bb\.?\s*com\b",
        r"\bb\.?\s*arch\b", r"\bdiploma\b",
    ]
    short_degree_patterns = [r"\bbca\b", r"\bmca\b"]
    degree_patterns = strong_degree_patterns + short_degree_patterns
    institution_keywords = [
        "university", "college", "institute", "school", "engineering",
        "computer science", "information technology",
    ]
    edu_lines = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for idx, line in enumerate(lines):
        clean = line.strip()
        clean_lower = clean.lower()
        if _is_education_noise(clean_lower):
            continue
        has_degree = any(re.search(pattern, clean_lower) for pattern in degree_patterns)
        if has_degree:
            edu_lines.append(clean)
            for nearby in lines[idx + 1:idx + 3]:
                nearby_lower = nearby.lower()
                if _is_education_noise(nearby_lower):
                    continue
                if any(kw in nearby_lower for kw in institution_keywords) and len(nearby) <= 140:
                    edu_lines.append(nearby)
            continue
        if any(kw in clean_lower for kw in institution_keywords) and len(clean) <= 100:
            previous = " ".join(
                line for line in lines[max(0, idx - 2):idx]
                if not _is_education_noise(line.lower())
            ).lower()
            next_text = " ".join(
                line for line in lines[idx + 1:idx + 3]
                if not _is_education_noise(line.lower())
            ).lower()
            context = f"{previous} {next_text}"
            if any(re.search(pattern, context) for pattern in strong_degree_patterns):
                edu_lines.append(clean)
    return " | ".join(dict.fromkeys(edu_lines)) if edu_lines else None


def _is_education_noise(line_lower: str) -> bool:
    noisy_terms = [
        "subject", "sem-", "semester", "third year", "first year", "second year",
        "students", "teach", "teaching", "course", "curriculum", "projects",
        "contact", "phone", "email", "current address", "relevant positions",
    ]
    return any(term in line_lower for term in noisy_terms)


def _extract_experience(text: str) -> str:
    patterns = [
        r"(\d+\.?\d*)\s*\+?\s*years?\s+of\s+experience",
        r"(\d+\.?\d*)\s*\+?\s*years?\s+experience",
        r"experience\s*[:\-]?\s*(\d+\.?\d*)\s*\+?\s*years?",
        r"(\d+\.?\d*)\s*\+?\s*yrs?\s+(?:of\s+)?experience",
        r"total\s+experience\s*[:\-]?\s*(\d+\.?\d*)\s*\+?\s*(?:years?|yrs?)",
        r"work\s+experience\s*[:\-]?\s*(\d+\.?\d*)\s*\+?\s*(?:years?|yrs?)",
        r"(\d+\.?\d*)\s*\+?\s*(?:years?|yrs?)\s+in\s+(?:software|it|development|engineering)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return f"{match.group(1)} years"
    return None
