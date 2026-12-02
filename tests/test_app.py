"""Integration and matching regression tests using synthetic documents only."""
import io
import tempfile
import unittest
from pathlib import Path
from docx import Document
from pypdf import PdfWriter
from backend.app import create_app
from backend.ml_skill_matcher import match_skills, SKILLS, ROLES

HEADERS = {'X-Requested-With': 'ResumeAnalyzer'}

def resume(text='Python, JavaScript, C++, Node.js, machine learning'):
    document = Document()
    document.add_paragraph(text)
    stream = io.BytesIO()
    document.save(stream)
    stream.seek(0)
    return stream

class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app({'TESTING':True,'SECRET_KEY':'test-only', 'DATABASE':str(Path(self.temp.name)/'test.sqlite3')})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def signup(self, name='student'):
        return self.client.post('/signup',json={'username':name,'email':name+'@example.test','password':'test-password'},headers=HEADERS)

    def login(self, name='student', password='test-password'):
        return self.client.post('/login',json={'username':name,'password':password},headers=HEADERS)

    def authenticate(self):
        self.assertEqual(self.signup().status_code,201)
        self.assertEqual(self.login().status_code,200)

    def analyze(self, stream=None, name='resume.DOCX', skills='python,java,c++,c,nodejs,machine learning'):
        return self.client.post('/analyze',data={'resume':(stream if stream is not None else resume(),name),'skills':skills},headers=HEADERS)

    def test_authentication(self):
        self.assertEqual(self.client.get('/history').status_code,401)
        self.assertEqual(self.client.get('/index.html').status_code,302)
        self.assertEqual(self.analyze().status_code,401)
        self.authenticate()
        self.assertEqual(self.signup().status_code,409)
        self.assertEqual(self.login(password='wrong').status_code,401)
        self.assertEqual(self.client.get('/session').json['username'],'student')
        self.assertEqual(self.client.post('/logout',headers=HEADERS).status_code,200)
        self.assertEqual(self.client.get('/session').status_code,401)

    def test_csrf_and_validation(self):
        self.assertEqual(self.client.post('/signup',json={}).status_code,403)
        self.assertEqual(self.client.post('/signup',json={'username':3},headers=HEADERS).status_code,400)
        self.assertEqual(self.client.post('/signup',json={'username':'bad name','email':'x','password':'x'},headers=HEADERS).status_code,400)

    def test_analysis_and_isolation(self):
        self.authenticate()
        response = self.analyze(name='../../resume.DOCX')
        self.assertEqual(response.status_code,200,response.json)
        result = response.json
        self.assertEqual(result['matched_skills'],['python','c++','nodejs','machine learning'])
        self.assertEqual(result['missing_skills'],['java','c'])
        self.assertEqual(result['score'],66.67)
        rid = result['id']
        self.assertEqual(self.client.get('/history').json[0]['resume'],'resume.DOCX')
        self.assertEqual(self.client.get(f'/results/{rid}').status_code,200)
        self.client.post('/logout',headers=HEADERS)
        self.signup('other'); self.login('other')
        self.assertEqual(self.client.get('/history').json,[])
        self.assertEqual(self.client.get(f'/results/{rid}').status_code,404)

    def test_bad_uploads(self):
        self.authenticate()
        for stream,name,skills in [(io.BytesIO(b'bad'),'fake.pdf','python'),(io.BytesIO(b'bad'),'fake.docx','python'),(resume(),'resume.exe','python'),(resume(),'resume.docx',''),(resume(),'resume.docx','unknown'),(resume(''),'empty.docx','python')]:
            with self.subTest(name=name,skills=skills):
                self.assertEqual(self.analyze(stream,name,skills).status_code,400)
        self.assertEqual(self.client.post('/analyze',data={'skills':'python'},headers=HEADERS).status_code,400)
        self.assertEqual(self.analyze(io.BytesIO(b'x'*(5*1024*1024)),'big.pdf','python').status_code,413)
        self.assertEqual(self.client.get('/history').json,[])

    def test_pdf(self):
        # Construct a minimal text PDF without an additional test dependency.
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        writer = PdfWriter(); page = writer.add_blank_page(300,300)
        font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
        content = DecodedStreamObject(); content.set_data(b'BT /F1 12 Tf 20 250 Td (Python and SQL) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(content)
        stream = io.BytesIO(); writer.write(stream); stream.seek(0)
        self.authenticate()
        result = self.analyze(stream,'resume.pdf','python,sql,java')
        self.assertEqual(result.status_code,200,result.json)
        self.assertEqual(result.json['matched_skills'],['python','sql'])

    def test_catalog_and_routes(self):
        self.authenticate()
        self.assertTrue(all(s in SKILLS for values in ROLES.values() for s in values))
        for path in ('/index.html','/login.html','/signup.html','/history.html','/result.html','/style.css','/script.js','/theme.js','/catalog'):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code,200)
        self.assertEqual(self.client.get('/.env').status_code,404)

class MatcherTests(unittest.TestCase):
    def test_boundaries(self):
        result = match_skills('JavaScript MySQL C++ deep learning', ['java','sql','c','c++','machine learning','deep learning'])
        self.assertEqual(result['matched_skills'],['c++','deep learning'])
        self.assertEqual(result['score'],33.33)

    def test_aliases_and_duplicates(self):
        result = match_skills('NODE.JS and Natural Language\nProcessing', ['nodejs','NLP','nlp'])
        self.assertEqual(result['score'],100)
        self.assertEqual(len(result['matched_skills']),2)

    def test_empty(self):
        with self.assertRaises(ValueError): match_skills('', ['python'])
        with self.assertRaises(ValueError): match_skills('Python', [])

if __name__ == '__main__': unittest.main()
