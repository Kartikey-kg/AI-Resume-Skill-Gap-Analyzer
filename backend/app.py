"""Flask application serving the UI and authenticated resume analysis API."""
import json
import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from flask import Flask, jsonify, request, session, redirect, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

if __package__:
    from .resume_parser import extract_text
    from .ml_skill_matcher import match_skills, SKILLS, ROLES, normalize
else:
    from resume_parser import extract_text
    from ml_skill_matcher import match_skills, SKILLS, ROLES, normalize

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / '.env')

def create_app(config=None):
    """Create an independently configurable app, including its database schema."""
    app = Flask(__name__, static_folder=None)
    app.config.update(SECRET_KEY=os.getenv('SECRET_KEY') or secrets.token_hex(32),
                      DATABASE=os.getenv('DATABASE_PATH') or str(ROOT / 'instance' / 'analyzer.sqlite3'),
                      MAX_CONTENT_LENGTH=5 * 1024 * 1024,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                      SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE') == '1')
    if config:
        app.config.update(config)
    database_path = Path(app.config['DATABASE'])
    if not database_path.is_absolute():
        database_path = ROOT / database_path
    app.config['DATABASE'] = str(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    def connect():
        db = sqlite3.connect(app.config['DATABASE'], timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
        return db

    with closing(connect()) as db, db:
        db.executescript('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE, password TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS analysis_results (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
            resume_name TEXT NOT NULL, result TEXT NOT NULL, analyzed_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS history_user ON analysis_results(user_id, id);''')

    def error(message, status=400):
        return jsonify(error=message), status

    def authenticated(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get('user_id'):
                return error('Please log in.', 401)
            return view(*args, **kwargs)
        return wrapped

    @app.before_request
    def protect_writes():
        # A custom header plus no CORS prevents cross-origin form submissions.
        if request.method == 'POST' and request.headers.get('X-Requested-With') != 'ResumeAnalyzer':
            return error('Missing request verification header.', 403)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return response

    @app.errorhandler(413)
    def too_large(_):
        return error('Upload exceeds the 5 MB request limit.', 413)

    @app.errorhandler(500)
    def internal_error(_):
        return error('An unexpected server error occurred.', 500)

    @app.get('/')
    def root():
        return redirect('/index.html' if session.get('user_id') else '/login.html')

    @app.get('/<path:filename>')
    def frontend(filename):
        allowed = {'index.html','login.html','signup.html','result.html','history.html','script.js','theme.js','style.css'}
        if filename not in allowed:
            return error('Not found.', 404)
        if filename in {'index.html','result.html','history.html'} and not session.get('user_id'):
            return redirect('/login.html')
        return send_from_directory(ROOT / 'frontend', filename)

    @app.post('/signup')
    def signup():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not all(isinstance(data.get(k), str) for k in ('username','email','password')):
            return error('Username, email and password are required.')
        username, email, password = data['username'].strip(), data['email'].strip(), data['password']
        if not re.fullmatch(r'[A-Za-z0-9_.-]{3,40}', username):
            return error('Username must be 3–40 letters, digits, dots, underscores or hyphens.')
        if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            return error('Enter a valid email address.')
        if not 8 <= len(password) <= 128:
            return error('Password must contain 8–128 characters.')
        try:
            with closing(connect()) as db, db:
                db.execute('INSERT INTO users(username,email,password) VALUES (?,?,?)', (username,email,generate_password_hash(password)))
        except sqlite3.IntegrityError:
            return error('Username or email already exists.', 409)
        return jsonify(message='Signup successful'), 201

    @app.post('/login')
    def login():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and len(data[k]) <= 128 for k in ('username','password')):
            return error('Invalid credentials.', 401)
        with closing(connect()) as db:
            user = db.execute('SELECT * FROM users WHERE username=?', (data['username'].strip(),)).fetchone()
        if not user or not check_password_hash(user['password'], data['password']):
            return error('Invalid credentials.', 401)
        session.clear()
        session.update(user_id=user['id'], username=user['username'])
        return jsonify(message='Login successful', username=user['username'])

    @app.post('/logout')
    def logout():
        session.clear()
        return jsonify(message='Logged out')

    @app.get('/session')
    @authenticated
    def current_user():
        return jsonify(username=session['username'])

    @app.get('/catalog')
    @authenticated
    def catalog():
        return jsonify(skills=SKILLS, roles=ROLES)

    @app.post('/analyze')
    @authenticated
    def analyze():
        file = request.files.get('resume')
        skills = list(dict.fromkeys(normalize(s) for s in request.form.get('skills','').split(',') if s.strip()))
        if not file or not file.filename:
            return error('Select a resume.')
        if not skills or any(s not in SKILLS for s in skills):
            return error('Select at least one supported skill.')
        try:
            result = match_skills(extract_text(file.stream, file.filename), skills)
        except ValueError as exc:
            return error(str(exc))
        name = secure_filename(file.filename)[:200] or 'resume'
        date = datetime.now(timezone.utc).isoformat(timespec='seconds')
        with closing(connect()) as db, db:
            cursor = db.execute('INSERT INTO analysis_results(user_id,resume_name,result,analyzed_at) VALUES (?,?,?,?)',
                                (session['user_id'],name,json.dumps(result),date))
            result['id'] = cursor.lastrowid
        return jsonify(result)

    @app.get('/history')
    @authenticated
    def history():
        with closing(connect()) as db:
            rows = db.execute('SELECT * FROM analysis_results WHERE user_id=? ORDER BY id DESC', (session['user_id'],)).fetchall()
        return jsonify([dict(json.loads(r['result']), id=r['id'], resume=r['resume_name'], date=r['analyzed_at']) for r in rows])

    @app.get('/results/<int:result_id>')
    @authenticated
    def result(result_id):
        with closing(connect()) as db:
            row = db.execute('SELECT * FROM analysis_results WHERE id=? AND user_id=?', (result_id,session['user_id'])).fetchone()
        if not row:
            return error('Result not found.', 404)
        return jsonify(dict(json.loads(row['result']), id=row['id'], resume=row['resume_name'], date=row['analyzed_at']))

    return app

if __name__ == '__main__':
    create_app().run(host=os.getenv('HOST','127.0.0.1'), port=int(os.getenv('PORT','5000')), debug=False)
