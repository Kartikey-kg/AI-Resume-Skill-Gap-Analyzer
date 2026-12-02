"""Boundary-aware skill detection and TF-IDF evidence scoring."""
import csv
import re
import unicodedata
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ALIASES = {'nodejs': ('node.js', 'node js'), 'react': ('react.js', 'reactjs'),
           'nlp': ('natural language processing',), 'cyber security': ('cybersecurity',),
           'ci/cd': ('continuous integration and continuous delivery', 'ci cd'),
           'aws': ('amazon web services',), 'javascript': ('java script',),
           'data structures': ('data structure',)}
ROLES = {
    'web': ['html','css','javascript','react','responsive design'],
    'frontend': ['html','css','javascript','react'],
    'backend': ['python','java','sql','flask','django'],
    'fullstack': ['html','css','javascript','react','python','sql'],
    'data': ['python','sql','data analysis','machine learning'],
    'analyst': ['sql','data analysis','python'],
    'ml': ['python','machine learning','deep learning'],
    'ai': ['python','machine learning','deep learning','nlp'],
    'software': ['java','python','c++','data structures'],
    'cloud': ['aws','docker','kubernetes'],
    'devops': ['aws','docker','kubernetes','ci/cd'],
    'cyber': ['cyber security','networking','linux'],
}

def normalize(text):
    """Normalize case and whitespace without discarding technical punctuation."""
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())

with Path(__file__).with_name('skills_dataset.csv').open(encoding='utf-8') as source:
    SKILLS = tuple(dict.fromkeys(normalize(row['skill']) for row in csv.DictReader(source)))

def match_skills(resume_text, selected_skills):
    """Require complete keyword/alias evidence; similarity alone is not proof of a skill."""
    text = normalize(resume_text)
    skills = list(dict.fromkeys(normalize(s) for s in selected_skills if normalize(s)))
    if not skills or not text:
        raise ValueError('Resume text and at least one skill are required.')
    matched, missing, evidence = [], [], {}
    # TF-IDF measures lexical overlap for each skill, not semantic proficiency.
    vectorizer = TfidfVectorizer(token_pattern=r'(?u)\b\w[\w+#./-]*', lowercase=False)
    try:
        vectors = vectorizer.fit_transform([text] + skills)
        similarities = cosine_similarity(vectors[:1], vectors[1:])[0]
    except ValueError:
        similarities = [0.0] * len(skills)
    for skill, similarity in zip(skills, similarities):
        variants = (skill,) + ALIASES.get(skill, ())
        found = next((v for v in variants if re.search(r'(?<![\w+#])' + re.escape(v) + r'(?![\w+#])', text)), None)
        (matched if found else missing).append(skill)
        evidence[skill] = {'keyword': found, 'similarity': round(float(similarity), 4)}
    return {'matched_skills': matched, 'missing_skills': missing,
            'score': round(100 * len(matched) / len(skills), 2), 'evidence': evidence}
