"""Rule-based structured resume parser.

The same rules are implemented in index.html for static hosting. This module
is used by server.py (and tests) so the optional Python backend returns a
structured profile, not just raw text.

Nothing is invented: fields that cannot be found are left empty/None.
"""

from __future__ import annotations

import re
from datetime import datetime

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

YEAR = r"(?:19[5-9]\d|20\d{2}|2100)"
MONTH_TOKEN = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DATE_TOKEN = rf"(?:{MONTH_TOKEN}\.?\s*)?{YEAR}"
DATE_RANGE_RE = re.compile(
    rf"({DATE_TOKEN})\s*(?:-|–|—|\bto\b)\s*(present|current|now|{DATE_TOKEN})",
    re.I,
)
YEAR_RE = re.compile(rf"\b({YEAR})\b")

SECTION_ALIASES = {
    "education": {
        "education", "academic background", "academic qualifications", "academics",
        "educational qualifications", "educational qualification", "education details",
        "academic details", "academic history", "scholastics", "qualifications",
    },
    "experience": {
        "experience", "work experience", "professional experience", "employment",
        "employment history", "work history", "career history", "professional background",
        "industrial experience", "industry experience", "professional employment",
    },
    "internships": {
        "internship", "internships", "internship experience", "internships experience",
        "internship history", "summer internships",
    },
    "projects": {
        "projects", "academic projects", "personal projects", "key projects",
        "selected projects", "project experience", "side projects",
    },
    "skills": {
        "skills", "technical skills", "core skills", "key skills", "technologies",
        "technology", "tech stack", "technical proficiency", "technical expertise",
        "programming languages", "tools and technologies", "tools & technologies",
        "technical skills and interests", "computer skills",
    },
    "interests": {
        "interests", "interests and hobbies", "interests & hobbies", "hobbies",
        "areas of interest", "extracurricular activities", "extracurriculars",
        "activities and interests",
    },
    "other": {
        "summary", "profile", "objective", "career objective", "about me",
        "achievements", "awards", "certifications", "certificates", "publications",
        "languages", "references", "volunteer experience", "leadership",
    },
}

ALIAS_TO_SECTION = {
    alias: section for section, aliases in SECTION_ALIASES.items() for alias in aliases
}

DEGREE_PATTERNS = [
    (r"\bph\.?\s*d\.?\b|\bdoctor of philosophy\b", "Ph.D"),
    (r"\bm\.?\s*tech\.?\b|\bmaster of technology\b", "M.Tech"),
    (r"\bm\.?\s*e\.?\b|\bmaster of engineering\b", "M.E."),
    (r"\bmba\b|\bm\.?\s*b\.?\s*a\.?\b|\bmaster of business administration\b", "MBA"),
    (r"\bm\.?\s*sc\.?\b|\bm\.?\s*s\.?\b|\bmaster of science\b", "M.Sc"),
    (r"\bm\.?\s*com\.?\b|\bmaster of commerce\b", "M.Com"),
    (r"\bm\.?\s*a\.?\b|\bmaster of arts\b", "M.A."),
    (r"\bb\.?\s*tech\.?\b|\bbachelor of technology\b", "B.Tech"),
    (r"\bb\.?\s*e\.?\b|\bbachelor of engineering\b", "B.E."),
    (r"\bb\.?\s*sc\.?\b|\bb\.?\s*s\.?\b|\bbachelor of science\b", "B.Sc"),
    (r"\bbba\b|\bb\.?\s*b\.?\s*a\.?\b|\bbachelor of business administration\b", "BBA"),
    (r"\bb\.?\s*com\.?\b|\bbachelor of commerce\b", "B.Com"),
    (r"\bb\.?\s*a\.?\b|\bbachelor of arts\b", "B.A."),
    (r"\bdiploma\b|\bpolytechnic\b", "Diploma"),
    (r"\bclass\s*xii\b|\b12th\b|\bhigher secondary\b|\bsenior secondary\b", "Class XII"),
    (r"\bclass\s*x\b|\b10th\b|\bsecondary school\b", "Class X"),
]

BRANCH_PATTERNS = [
    (r"\bcomputer science(?: and engineering)?\b|\bcse\b|\bcomputer engineering\b|\bcomputers?\b", "Computer Science"),
    (r"\binformation technology\b", "Information Technology"),
    (r"\belectronics(?: and communication)?(?: engineering)?\b|\bece\b|\belectronics\b", "Electronics & Communication"),
    (r"\belectrical(?: engineering)?\b|\bee\b", "Electrical Engineering"),
    (r"\bmechanical(?: engineering)?\b", "Mechanical Engineering"),
    (r"\bcivil(?: engineering)?\b", "Civil Engineering"),
    (r"\bchemical(?: engineering)?\b", "Chemical Engineering"),
    (r"\baerospace(?: engineering)?\b|\baeronautical\b", "Aerospace Engineering"),
    (r"\bbiotechnology\b|\bbio technology\b", "Biotechnology"),
    (r"\bdata science\b|\bdata analytics\b", "Data Science"),
    (r"\bartificial intelligence\b|\bai\s*&\s*ml\b|\bmachine learning\b|\baiml\b", "Artificial Intelligence & Machine Learning"),
    (r"\bbusiness analytics\b", "Business Analytics"),
    (r"\bhuman resources?\b|\bhr\b", "Human Resources"),
    (r"\bfinance\b", "Finance"),
    (r"\bmarketing\b", "Marketing"),
    (r"\boperations\b", "Operations"),
    (r"\beconomics\b", "Economics"),
    (r"\bmathematics\b|\bmaths\b", "Mathematics"),
    (r"\bphysics\b", "Physics"),
    (r"\bchemistry\b", "Chemistry"),
    (r"\bdesign\b", "Design"),
]

KNOWN_INSTITUTIONS = [
    ("indian institute of technology bombay", "IIT Bombay"),
    ("indian institute of technology delhi", "IIT Delhi"),
    ("indian institute of technology madras", "IIT Madras"),
    ("indian institute of technology kanpur", "IIT Kanpur"),
    ("indian institute of technology roorkee", "IIT Roorkee"),
    ("indian institute of technology kharagpur", "IIT Kharagpur"),
    ("indian institute of technology guwahati", "IIT Guwahati"),
    ("iit bombay", "IIT Bombay"), ("iitb", "IIT Bombay"),
    ("iit delhi", "IIT Delhi"), ("iitd", "IIT Delhi"),
    ("iit madras", "IIT Madras"), ("iitm", "IIT Madras"),
    ("iit kanpur", "IIT Kanpur"), ("iitk", "IIT Kanpur"),
    ("iit roorkee", "IIT Roorkee"), ("iitr", "IIT Roorkee"),
    ("iit kharagpur", "IIT Kharagpur"), ("iitkgp", "IIT Kharagpur"),
    ("iit guwahati", "IIT Guwahati"), ("iitg", "IIT Guwahati"),
    ("bits pilani", "BITS Pilani"),
    ("birla institute of technology and science", "BITS Pilani"),
    ("iim ahmedabad", "IIM Ahmedabad"), ("iima", "IIM Ahmedabad"),
    ("wilson college", "Wilson College, Mumbai"),
    ("nmims", "NMIMS Mumbai"),
    ("bangalore institute of technology", "Bangalore Institute of Technology"),
    ("sastra university", "SASTRA University"),
    ("university of mumbai", "University of Mumbai"),
    ("bharathidasan university", "Bharathidasan University"),
    ("delhi technological university", "Delhi Technological University"),
    ("netaji subhas university of technology", "Netaji Subhas University of Technology"),
    ("vit vellore", "VIT Vellore"),
    ("manipal institute of technology", "Manipal Institute of Technology"),
    ("stanford university", "Stanford University"),
    ("university of pennsylvania", "University of Pennsylvania"),
]

INSTITUTION_RE = re.compile(
    r"\b(?:university|college|institute|school|academy|polytechnic)\b", re.I
)
TITLE_RE = re.compile(
    r"\b(?:intern|internship|engineer|engineering|developer|analyst|consultant|manager|"
    r"designer|scientist|associate|lead|head|founder|co-founder|architect|administrator|"
    r"specialist|officer|executive|coordinator|trainee|apprentice|freelance|software|"
    r"data|product|marketing|research|finance|operations|sales|business|web|mobile|"
    r"frontend|front-end|backend|back-end|full[\s-]?stack|devops|qa|test|programmer|"
    r"recruiter|strategist|president|director|principal)\b",
    re.I,
)
EMPLOYMENT_RE = re.compile(
    r"\b(full[\s-]?time|part[\s-]?time|contract(?:or)?|freelance|temporary|apprentice|internship)\b",
    re.I,
)
BULLET_RE = re.compile(r"^\s*(?:[-*•●▪◦‣·]|\d+[.)])\s*")
ACHIEVEMENT_RE = re.compile(
    r"\b(?:improved|increased|reduced|saved|won|awarded|achieved|led|scaled|optimized|"
    r"automated|launched|delivered|shipped|built|designed|developed|created|accelerated|"
    r"grew|cut|raised)\b|\d+(?:\.\d+)?\s*(?:%|x|k|m|bn|cr|lakh|crore|users|hours|months|years)",
    re.I,
)
TECH_LINE_RE = re.compile(r"^(?:technologies|tech stack|tools|skills)\s*[:\-]\s*(.+)$", re.I)
LABEL_RE = re.compile(r"^(responsibilities|achievements|description|key responsibilities|impact)\s*[:\-]\s*(.*)$", re.I)

SKILL_VOCAB = [
    "python", "java", "javascript", "typescript", "c", "c++", "c#", "go", "rust",
    "kotlin", "swift", "php", "ruby", "scala", "sql", "nosql", "html", "css",
    "react", "next.js", "vue", "angular", "node", "express", "django", "flask",
    "fastapi", "spring", "rails", "graphql", "rest", "api", "android", "ios",
    "mobile", "flutter", "react native", "aws", "gcp", "azure", "cloud", "docker",
    "kubernetes", "terraform", "git", "linux", "firebase", "mongodb", "postgresql",
    "mysql", "redis", "kafka", "spark", "hadoop", "airflow", "tensorflow", "pytorch",
    "pandas", "numpy", "scikit-learn", "ml", "ai", "llm", "nlp", "data", "analytics",
    "testing", "jest", "selenium", "cypress", "devtools", "embedded", "iot",
    "security", "figma", "excel", "tableau", "power bi", "photoshop", "seo",
    "content", "salesforce", "sap", "jira", "confluence",
]
SKILL_ALIAS = {
    "node.js": "node", "nodejs": "node", "react.js": "react", "reactjs": "react",
    "js": "javascript", "ts": "typescript", "golang": "go",
    "artificial intelligence": "ai", "machine learning": "ml", "llms": "llm",
    "large language models": "llm", "developer tools": "devtools",
    "dev tools": "devtools", "open-source": "open source", "e-commerce": "ecommerce",
    "healthtech": "health", "postgres": "postgresql",
}
INTEREST_WORDS = [
    "fintech", "saas", "devtools", "developer tools", "ai", "ml", "health",
    "edtech", "ecommerce", "open source", "security", "mobility", "climate",
    "gaming", "creator economy", "consumer", "b2b", "enterprise",
]


def clean_line(value: str) -> str:
    return re.sub(r"[ \t]+", " ", (value or "").strip())


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def heading_for(line: str) -> str | None:
    raw = clean_line(line)
    if not raw or len(raw) > 70:
        return None
    if ":" in raw:
        before, after = raw.split(":", 1)
        if after.strip():
            return None
        raw = before
    key = norm(raw)
    return ALIAS_TO_SECTION.get(key)


def split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {k: [] for k in (*SECTION_ALIASES.keys(), "preamble")}
    current = "preamble"
    for line in lines:
        cleaned = clean_line(line)
        section = heading_for(cleaned)
        if section:
            current = section
            continue
        sections[current].append(cleaned)
    return sections


def canonical_degree(text: str) -> str:
    for pattern, label in DEGREE_PATTERNS:
        if re.search(pattern, text, re.I):
            return label
    return ""


def canonical_branch(text: str) -> str:
    for pattern, label in BRANCH_PATTERNS:
        if re.search(pattern, text, re.I):
            return label
    return ""


def find_institution(text: str) -> str:
    normalized = norm(text)
    for alias, label in KNOWN_INSTITUTIONS:
        if re.search(rf"\b{re.escape(norm(alias))}\b", normalized):
            return label
    for segment in re.split(r"[|,;]", text):
        if INSTITUTION_RE.search(segment):
            candidate = re.sub(r"\([^)]*\)", " ", segment)
            candidate = DATE_RANGE_RE.sub(" ", candidate)
            candidate = YEAR_RE.sub(" ", candidate)
            candidate = re.sub(
                r"\b(?:cgpa|gpa|percentage|expected|graduation|graduated)\b.*$", " ",
                candidate, flags=re.I,
            )
            candidate = re.sub(r"^[\s\-–—:]+|[\s\-–—:]+$", "", candidate)
            candidate = clean_line(candidate)
            if 3 <= len(candidate) <= 100:
                return candidate
    return ""


def find_specialization(text: str, degree: str) -> str:
    branch = canonical_branch(text)
    if branch:
        return branch
    if degree:
        tail = text
        match = re.search(
            rf"\b{re.escape(degree)}\b[^,|;]*?\b(?:in|of)\s+([A-Za-z][A-Za-z &/.\-]{{2,50}})",
            tail, re.I,
        )
        if not match:
            match = re.search(r"\b(?:in|of)\s+([A-Za-z][A-Za-z &/.\-]{2,50})", tail, re.I)
        if match:
            value = re.split(
                r"\s+(?:at|from|with)\s+|[,|;()]|\b(?:19|20)\d{2}\b",
                match.group(1), maxsplit=1, flags=re.I,
            )[0]
            value = clean_line(value).strip(" .-")
            if 2 <= len(value) <= 60 and not INSTITUTION_RE.search(value):
                return value
    return ""


def find_years(text: str) -> tuple[int | None, int | None]:
    match = DATE_RANGE_RE.search(text)
    if match:
        start = int(re.search(YEAR, match.group(1)).group(0))
        end_text = match.group(2)
        end_match = re.search(YEAR, end_text)
        end = int(end_match.group(0)) if end_match else None
        if end is not None and end < start:
            start, end = end, start
        return start, end
    years = [int(y) for y in YEAR_RE.findall(text)]
    years = [y for y in years if 1950 <= y <= 2100]
    unique = list(dict.fromkeys(years))
    if len(unique) == 1:
        return None, unique[0]
    if len(unique) >= 2:
        return unique[0], unique[1]
    return None, None


def find_score(text: str) -> str | None:
    match = re.search(
        r"(?:CGPA|GPA)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:/\s*(\d+(?:\.\d+)?))?",
        text, re.I,
    )
    if match:
        return f"{match.group(1)}/{match.group(2)}" if match.group(2) else match.group(1)
    match = re.search(r"(\d{2,3}(?:\.\d+)?)\s*%", text)
    if match:
        return f"{match.group(1)}%"
    match = re.search(r"(\d+(?:\.\d+)?)\s*/\s*10\b", text)
    if match:
        return f"{match.group(1)}/10"
    return None


def parse_education(lines: list[str]) -> list[dict]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for raw in lines:
        line = clean_line(raw)
        if not line:
            continue
        is_degree = bool(canonical_degree(line))
        if is_degree and any(canonical_degree(x) for x in current):
            blocks.append(current)
            current = []
        current.append(line)
    if current:
        blocks.append(current)

    results: list[dict] = []
    for block in blocks:
        text = " | ".join(block)
        degree = canonical_degree(text)
        institution = find_institution(text)
        if not degree and not institution:
            continue
        start, graduation = find_years(text)
        results.append({
            "degree": degree,
            "institution": institution,
            "specialization": find_specialization(text, degree),
            "start_year": start,
            "graduation_year": graduation,
            "cgpa": find_score(text),
        })
    return results


def _month_index(value: str) -> int | None:
    match = re.match(rf"\s*({MONTH_TOKEN})?\.?\s*({YEAR})", value or "", re.I)
    if not match:
        return None
    month = MONTHS.get((match.group(1) or "jan").lower(), 1)
    return int(match.group(2)) * 12 + month


def _duration(start: str, end: str) -> str:
    if not start or not end:
        return ""
    start_idx, end_idx = _month_index(start), _month_index(end)
    if start_idx is None or end_idx is None or end_idx < start_idx:
        return ""
    months = end_idx - start_idx
    if months <= 0:
        return ""
    years, rem = divmod(months, 12)
    parts = []
    if years:
        parts.append(f"{years} yr" + ("s" if years != 1 else ""))
    if rem:
        parts.append(f"{rem} mo" + ("s" if rem != 1 else ""))
    return " ".join(parts)


def _job_head(block: list[str]) -> tuple[str, str]:
    head_lines = [x for x in block if not BULLET_RE.match(x)]
    candidates: list[str] = []
    for line in head_lines:
        if DATE_RANGE_RE.search(line) and len(line) < 20:
            continue
        if TECH_LINE_RE.match(line) or LABEL_RE.match(line):
            continue
        for piece in re.split(r"\s+(?:at|@)\s+|[|—–,]", line, flags=re.I):
            piece = clean_line(piece)
            if piece and len(piece) <= 120:
                candidates.append(piece)
    candidates = [re.sub(r"\s*\([^)]*\)\s*", " ", x).strip(" ,;-") for x in candidates]
    candidates = [x for x in candidates if x and not DATE_RANGE_RE.fullmatch(x)]

    title = ""
    company = ""
    for candidate in candidates:
        if not title and TITLE_RE.search(candidate) and len(candidate.split()) <= 8:
            title = candidate
            continue
        if not company and len(candidate) >= 2 and not TITLE_RE.search(candidate):
            company = candidate
    if not title:
        # A single non-title line followed by a title line is usually the company.
        for candidate in candidates:
            if TITLE_RE.search(candidate):
                title = candidate
                break
    if not company:
        for candidate in candidates:
            if candidate != title and len(candidate) >= 2 and not TITLE_RE.search(candidate):
                company = candidate
                break
    if not title and candidates:
        title = ""
    if not company and candidates:
        # Keep an honest empty company rather than guessing from a bullet.
        company = ""
    return title, company


def _experience_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for raw in lines:
        line = clean_line(raw)
        if not line:
            continue
        starts_new = False
        if current:
            has_date = any(DATE_RANGE_RE.search(x) for x in current)
            has_bullet = any(BULLET_RE.match(x) for x in current)
            if DATE_RANGE_RE.search(line):
                starts_new = has_date
            elif BULLET_RE.match(line):
                starts_new = False
            elif TECH_LINE_RE.match(line) or LABEL_RE.match(line):
                starts_new = False
            elif has_bullet:
                starts_new = True
            elif has_date and not TITLE_RE.search(line) and len(line.split()) <= 8:
                # A short non-bullet line after a dated entry is normally the
                # next company/role header, not a responsibility sentence.
                starts_new = True
        if starts_new:
            blocks.append(current)
            current = []
        current.append(line)
    if current:
        blocks.append(current)
    return blocks


def parse_experience(lines: list[str], forced_type: str = "") -> list[dict]:
    results: list[dict] = []
    for block in _experience_blocks(lines):
        text = " | ".join(block)
        title, company = _job_head(block)
        if not title and not company and not DATE_RANGE_RE.search(text):
            continue
        if company and INSTITUTION_RE.search(company) and not TITLE_RE.search(company):
            continue

        type_value = forced_type
        if not type_value:
            if re.search(r"\bintern", title, re.I):
                type_value = "Internship"
            else:
                match = EMPLOYMENT_RE.search(text)
                if match:
                    type_value = match.group(1).title().replace("Full-Time", "Full-time").replace("Part-Time", "Part-time")

        start_date = end_date = ""
        range_match = DATE_RANGE_RE.search(text)
        if range_match:
            start_date = clean_line(range_match.group(1))
            end_text = clean_line(range_match.group(2))
            end_date = "Present" if re.search(r"present|current|now", end_text, re.I) else end_text

        responsibilities: list[str] = []
        achievements: list[str] = []
        for line in block:
            if DATE_RANGE_RE.search(line) and len(line) < 24:
                continue
            if TECH_LINE_RE.match(line) or LABEL_RE.match(line):
                continue
            body = BULLET_RE.sub("", line).strip()
            if not body or body == title or body == company or len(body) < 8:
                continue
            if re.search(r"\b(?:technologies|tech stack|tools)\s*:", body, re.I):
                continue
            responsibilities.append(body)
            if ACHIEVEMENT_RE.search(body):
                achievements.append(body)

        techs: list[str] = []
        for line in block:
            match = TECH_LINE_RE.match(line)
            if match:
                techs.extend(_split_list(match.group(1)))
        block_norm = " " + norm(text) + " "
        for skill in SKILL_VOCAB:
            if re.search(rf"\b{re.escape(norm(skill))}\b", block_norm):
                techs.append(skill)
        techs = _dedupe(techs)

        results.append({
            "company": company,
            "designation": title,
            "employment_type": type_value,
            "start_date": start_date,
            "end_date": end_date,
            "duration": _duration(start_date, end_date),
            "responsibilities": _dedupe(responsibilities),
            "achievements": _dedupe(achievements),
            "technologies": techs,
        })
    return results


def parse_projects(lines: list[str]) -> list[dict]:
    """Keep academic/personal projects separate from employment records."""
    records: list[dict] = []
    current_name = ""
    current_body: list[str] = []

    def flush() -> None:
        nonlocal current_name, current_body
        if not current_name and not current_body:
            return
        text = " ".join(current_body).strip()
        source = f"{current_name} {text}".strip()
        block_norm = " " + norm(source) + " "
        technologies = [skill for skill in SKILL_VOCAB if re.search(rf"(?<![a-z0-9]){re.escape(norm(skill))}(?![a-z0-9])", block_norm)]
        records.append({"name": current_name, "description": text, "technologies": _dedupe(technologies)})
        current_name, current_body = "", []

    for raw in lines:
        line = clean_line(raw)
        if not line:
            continue
        if not BULLET_RE.match(line) and (not current_name or current_body):
            if current_name and current_body:
                flush()
            current_name = line.rstrip(":")
        else:
            current_body.append(BULLET_RE.sub("", line).strip())
    flush()
    return [record for record in records if record["name"] or record["description"]]


def _split_list(value: str) -> list[str]:
    parts = re.split(r"[,;|/•●▪◦‣·\n]|\s{2,}", value or "")
    return [clean_line(p).strip(" .-") for p in parts if clean_line(p).strip(" .-")]


def _norm_skill(value: str) -> str:
    key = clean_line(value).lower()
    return SKILL_ALIAS.get(key, key)


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    out = []
    for value in values:
        key = re.sub(r"\s+", " ", clean_line(value).lower())
        if key and key not in seen:
            seen.add(key)
            out.append(value)
    return out


def parse_personal(lines: list[str]) -> dict:
    joined = "\n".join(lines)
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", joined)
    phone_match = re.search(
        r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4}",
        joined,
    )
    phone = ""
    if phone_match:
        digits = re.sub(r"\D", "", phone_match.group(0))
        if 10 <= len(digits) <= 15:
            phone = clean_line(phone_match.group(0))

    name = ""
    for line in lines[:14]:
        value = clean_line(line)
        if not value or heading_for(value):
            continue
        if "@" in value or "http" in value.lower() or "|" in value or "," in value:
            continue
        if re.search(r"\d", value) or len(value) > 60:
            continue
        if norm(value) in {"resume", "curriculum vitae", "cv", "biodata", "bio data"}:
            continue
        words = value.split()
        if 2 <= len(words) <= 5 and re.fullmatch(r"[A-Za-z.'\- ]+", value):
            name = value
            break

    cities = [
        "Bengaluru", "Bangalore", "Mumbai", "Pune", "Chennai", "Gurugram", "Gurgaon",
        "Noida", "Delhi", "Hyderabad", "Kolkata", "Ahmedabad", "Jaipur", "Indore",
        "Chandigarh", "Coimbatore", "Kochi", "Trivandrum", "Bhubaneswar", "Nagpur",
    ]
    location = ""
    for line in lines[:16]:
        for city in cities:
            if re.search(rf"\b{re.escape(city)}\b", line, re.I):
                location = "Bengaluru" if city == "Bangalore" else "Gurugram" if city == "Gurgaon" else city
                break
        if location:
            break

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone,
        "location": location,
    }


def parse_resume(text: str) -> dict:
    """Parse plain resume text into the structured profile."""
    normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [clean_line(x) for x in normalized.split("\n")]
    sections = split_sections(lines)

    education_lines = sections["education"]
    if not education_lines:
        # No EDUCATION heading: only use degree-bearing lines from the resume,
        # never the experience/project sections.
        education_lines = [
            line for line in lines
            if canonical_degree(line)
        ]

    education = parse_education(education_lines)
    experience = parse_experience(sections["experience"])
    experience.extend(parse_experience(sections["internships"], forced_type="Internship"))
    experience = [x for x in experience if x["company"] or x["designation"]]
    projects = parse_projects(sections["projects"])

    if sections["skills"]:
        skill_values = []
        for line in sections["skills"]:
            skill_values.extend(_split_list(re.sub(r"^[^:]{1,30}:\s*", "", line)))
        section_text = " " + norm(" ".join(sections["skills"])) + " "
        for skill in SKILL_VOCAB:
            if re.search(rf"(?<![a-z0-9]){re.escape(norm(skill))}(?![a-z0-9])", section_text):
                skill_values.append(skill)
    else:
        block = " " + norm(normalized) + " "
        skill_values = [
            s for s in SKILL_VOCAB
            if re.search(rf"(?<![a-z0-9]){re.escape(norm(s))}(?![a-z0-9])", block)
        ]
    skills = _dedupe([_norm_skill(x) for x in skill_values if norm(x)])[:40]

    interest_values: list[str] = []
    for line in sections["interests"]:
        interest_values.extend(_split_list(re.sub(r"^[^:]{1,30}:\s*", "", line)))
    if not interest_values:
        block = " " + norm(normalized) + " "
        for word in INTEREST_WORDS:
            if re.search(rf"\b{re.escape(norm(word))}\b", block):
                interest_values.append(word)
    interests = _dedupe([_norm_skill(x) for x in interest_values if norm(x)])[:20]

    personal = parse_personal(lines)
    return {
        **personal,
        "education": education,
        "experience": experience,
        "projects": projects,
        "skills": skills,
        "interests": interests,
    }


if __name__ == "__main__":
    import json
    import sys

    source = sys.stdin.read() if len(sys.argv) == 1 else open(sys.argv[1], encoding="utf-8").read()
    print(json.dumps(parse_resume(source), indent=2, ensure_ascii=False))
