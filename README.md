# AI Resume Skill Gap Analyzer

A Flask-based web application that compares a text-based resume with skills selected for a target job role, identifies detected and missing skills, and presents a personalized learning checklist. It is intended for students and job seekers to review their resumes, not for automated hiring decisions.

## Problem and proposed solution

Manually comparing a resume against technical role requirements is time-consuming and inconsistent. This application extracts document text, normalizes it, checks complete skill names and known aliases, calculates TF-IDF cosine similarity as supporting evidence, and presents a transparent coverage score. The goal is to help users identify what to learn or describe more clearly.

## Features

- Account registration, login and logout with hashed passwords and signed session cookies.
- PDF and DOCX resume analysis; original documents are not saved by the application.
- Twelve role presets and 28 selectable skills, including custom combinations.
- Matched/missing skill lists, coverage bar, doughnut chart and learning recommendations.
- TF-IDF lexical evidence per selected skill.
- Private, persistent history with previous results available to reopen.
- Light/dark theme and browser print / Save as PDF report.
- Server-side validation and automated regression tests.

## Technology stack

| Layer | Technology |
|---|---|
| UI | HTML5, CSS3, vanilla JavaScript |
| Web/API | Python, Flask, Werkzeug |
| Storage | SQLite (Python standard library) |
| Document extraction | pypdf, python-docx |
| Text analysis | Python regex, Unicode normalization, scikit-learn TF-IDF and cosine similarity |
| Configuration | python-dotenv |
| Testing | Python unittest, Flask test client |

No external AI service, API key, Node.js build, NLP model download or cloud database is required. The previous spaCy/NLTK preprocessing removed technical punctuation and was unnecessary for the revised matching algorithm.

## Architecture and workflow

```mermaid
flowchart TD
    A[Browser: signup/login] --> B[Flask session and API]
    B --> C[(SQLite users)]
    D[Upload resume and select role/skills] --> B
    B --> E[Validate document and extract text]
    E --> F[Normalize and match keywords/aliases]
    F --> G[TF-IDF and cosine similarity]
    G --> H[Calculate coverage and recommendations]
    H --> I[(User-owned analysis history)]
    H --> J[Result page: chart and report]
    I --> J
```

The browser and API are served from the same origin. The application validates authentication before accessing resume analysis or history. The extracted text is used during processing and is not stored in SQLite. Only the sanitized filename, skill results, similarity evidence, owner ID and timestamp are saved.

## Folder structure

```text
AI-Resume-Skill-Gap-Analyzer-Updated/
├── backend/
│   ├── __init__.py
│   ├── app.py
│   ├── ml_skill_matcher.py
│   ├── resume_parser.py
│   ├── requirements.txt
│   └── skills_dataset.csv
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── history.html
│   ├── result.html
│   ├── script.js
│   ├── theme.js
│   └── style.css
├── examples/
│   └── sample_resume.docx
├── tests/
│   └── test_app.py
├── docs/
│   ├── REVIEW.md
│   └── TEST_RESULTS.md
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

`instance/analyzer.sqlite3` is created automatically at runtime and is intentionally excluded from Git.

## Installation on Windows (PowerShell)

Prerequisites: Python 3.11 or 3.12 recommended, a modern browser, internet access to install packages. The Windows Python launcher (`py`) must be installed; otherwise use `python` if it points to the desired interpreter.

Extract the ZIP, open PowerShell in the extracted project folder (the folder containing README.md), and run:

```powershell
py --list
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

If Python 3.11 is installed instead, substitute `py -3.11`. Paste the generated random value into `SECRET_KEY=` inside `.env`. Do not commit `.env`. Using the virtual environment executable directly avoids PowerShell activation-policy problems.

Start the server from the project root:

```powershell
.\.venv\Scripts\python.exe -m backend.app
```

Open **http://127.0.0.1:5000/** in your browser. Do not open the HTML files directly. Stop the server with Ctrl+C. For subsequent runs, only the start command is needed. To run on Linux/macOS, create a virtual environment with `python3 -m venv .venv`, use `.venv/bin/python` in place of the Windows executable, and `cp .env.example .env`.

### Environment configuration

| Variable | Default / purpose |
|---|---|
| SECRET_KEY | Random ephemeral key if omitted; set a persistent random secret for stable sessions |
| HOST | 127.0.0.1; local access only by default |
| PORT | 5000 |
| COOKIE_SECURE | 0 for localhost HTTP; set 1 behind HTTPS |
| DATABASE_PATH | `instance/analyzer.sqlite3` under the project root; use an absolute path for custom deployments |

The Flask development server is for local demonstration, not public production use. A production deployment needs HTTPS, a production WSGI server, rate limiting, persistent secrets, backup and retention policies, and resource isolation for document parsing.

## Usage and demonstration

1. Create an account with a username, email and password (at least 8 characters).
2. Log in, upload a text-based PDF or DOCX (request limit 5 MiB), and select a job role or individual skills.
3. Review detected and missing skills, score, chart and learning checklist.
4. Use **Print / Save PDF Report** and select Save as PDF in the browser print dialog.
5. Open History to revisit a previous analysis; log out when finished.

Try `examples/sample_resume.docx`, a newly generated fictional resume. Select **Web Developer**. It contains HTML, CSS, JavaScript and React but not responsive design, so the expected coverage is 4/5 = 80%. This is an illustrative expected result, not a measured model accuracy. Screenshots are not included because a full browser interaction test was blocked in the execution environment; see the test report.

## Algorithms and models

1. Unicode NFKC normalization, case folding and whitespace normalization retain punctuation such as `C++` and `Node.js`.
2. A boundary-aware regular expression detects full skill names and curated aliases. Java is not counted merely because JavaScript occurs; C is not counted merely because C++ occurs.
3. `TfidfVectorizer` fits on the resume and selected skill phrases; cosine similarity between the resume vector and each phrase gives lexical overlap evidence. The model is fitted per request, not a pretrained classifier or LLM.
4. To avoid partial-overlap false positives, a similarity value alone does not mark a skill as matched. The final classification requires complete keyword/alias evidence.
5. Coverage = detected unique selected skills / total unique selected skills × 100. Recommendations are the missing selected skills.

This score is a measure of textual coverage, not hiring probability, ATS compatibility, proficiency or model accuracy. Negation, context, synonyms outside the alias dictionary, layout extraction and implicit experience can affect results.

## API reference

Requests use the same origin as the frontend. All POST calls require `X-Requested-With: ResumeAnalyzer`; JSON requests also require `Content-Type: application/json`. Authentication uses the Flask session cookie.

| Method / path | Auth | Request / response |
|---|---|---|
| POST /signup | No | JSON username, email, password; 201 or validation error |
| POST /login | No | JSON username, password; sets session cookie |
| POST /logout | No | Clears session |
| GET /session | Yes | Current username |
| GET /catalog | Yes | Supported skills and role presets |
| POST /analyze | Yes | Multipart `resume` file and comma-separated `skills`; returns id, matched_skills, missing_skills, score, evidence |
| GET /history | Yes | Current user's analyses with filename, date and result fields |
| GET /results/{id} | Yes | One owned result; 404 if missing or not owned |

Errors use `{"error":"message"}` with appropriate 400, 401, 403, 404, 409, 413 or 500 status codes.

## Database

`users`: id (primary key), username and email (unique, case-insensitive), password (hash). `analysis_results`: id, user_id (foreign key), resume_name, result (JSON text), analyzed_at (UTC). An index supports user-specific history queries. SQL parameters are bound, not interpolated.

The old databases are intentionally not migrated or included: their histories have no reliable user ownership and contain private information. Register a fresh account in the revised version. Keep the original archive privately if old records are needed.

## Testing

From the project root after installation:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q backend tests
```

See [test results](docs/TEST_RESULTS.md) for observed outcomes and limitations. See [project review](docs/REVIEW.md) for the file-by-file changes.

## Applications, advantages and limitations

Useful for student placement preparation, self-assessment, career coaching and course planning. Benefits include transparent results, local execution, no paid AI API and persistent individual history. Limitations include no OCR for scanned files, no semantic embeddings or contextual proficiency assessment, curated skill coverage only, and SQLite suitability primarily for small local workloads. No accuracy benchmark or production security audit has been performed.

## Future scope

Potential improvements include OCR, user-defined job descriptions, richer alias dictionaries and context-aware skill evidence, accessibility and cross-browser testing, account deletion and password reset, rate limiting, and an evaluated benchmark with consented or synthetic data.

## Contributors and license

The supplied archive contains no verified contributor list or license. Repository owners should add accurate contributor attribution and an appropriate license before publishing. Do not assume public redistribution rights for the original material.
