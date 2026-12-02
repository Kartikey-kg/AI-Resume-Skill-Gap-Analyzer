# Verification report

## Environment

Linux, Python 3.13, Node.js 22.16.0. The package index was unavailable, so a fresh pip installation could not be completed. Flask 3.1.2, Werkzeug 3.1.5 and their pure-Python support files and metadata were extracted from the supplied virtual environment into a temporary test-only directory. Existing runtime packages included pypdf 5.9.0, python-docx 1.2.0, scikit-learn 1.8.0 and python-dotenv 1.2.2. No temporary test dependencies are distributed in this ZIP.

## Observed automated results

Nine unittest methods passed; several methods include multiple assertions and invalid-upload subtests. An initial run had six setup errors due to missing Werkzeug distribution metadata in the temporary dependency extraction. After recovering that metadata from the original archive, all nine passed. A non-fatal ResourceWarning for an unclosed file was emitted during the successful run; it was not conclusively isolated. Python compileall and Node syntax checks for both JS files passed.

| Test | Result |
|---|---|
| Account signup, duplicate rejection, login, bad password, logout and protected routes | PASS |
| Request verification header and invalid signup validation | PASS |
| DOCX parsing, C/C++ and Java/JavaScript boundaries, alias detection, exact score and filename sanitization | PASS |
| User-specific history and unauthorized result access | PASS |
| Corrupt PDF/DOCX, unsupported extension, missing/unknown skills, empty document, missing file and oversized request | PASS |
| Synthetic text PDF extraction and matching | PASS |
| Role catalog completeness, all frontend routes and private file blocking | PASS |
| Matching boundary, alias/deduplication and empty-input unit tests | PASS |
| Python compilation and JavaScript syntax checks | PASS |
| Live browser interaction | BLOCKED: system Chromium launched but local navigation returned ERR_BLOCKED_BY_ADMINISTRATOR |
| Windows fresh install, production deployment, visual appearance, interactive chart, actual print dialog | NOT VERIFIED |
| Dependency vulnerability scan, load test, accuracy benchmark | NOT PERFORMED |

No real resumes or existing accounts were used in tests. The original archive is not altered. Browser behavior is implemented but must be confirmed locally using the manual checklist below.

## Manual Windows checklist

After following the README setup, register two distinct accounts. In the first account analyze the synthetic DOCX using the Web Developer preset; expect 80% coverage. Confirm chart, learning recommendation, history link, dark theme and PDF printing. Log out and sign in as the second account; the history should be empty and the first account's result ID should return 404. Try an invalid upload and confirm that an error is displayed and no history entry is created. Repeat with a valid text PDF. Verify mobile layout by resizing the browser.

## Reproduction

`python -m unittest discover -s tests -v` from the repository root after dependency installation. The test suite uses temporary databases and synthetic documents. No test requires a real account or network service.
