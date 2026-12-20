"""Run after installing requirements: python -m unittest discover -s tests -v"""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from datetime import date,timedelta
from io import BytesIO
if importlib.util.find_spec('flask'):
    from app import app
    from db import init_sqlite, execute, get_db
    from werkzeug.security import generate_password_hash

@unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask dependency not installed')
class PortalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.old=dict(app.config)
        app.config.update(TESTING=True,DB_ENGINE='sqlite',SQLITE_PATH=str(Path(self.temp.name)/'test.sqlite'),UPLOAD_FOLDER=self.temp.name,SECRET_KEY='test-only',SESSION_COOKIE_SECURE=False)
        with app.app_context():
            init_sqlite()
            execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',('Admin','admin@example.com',generate_password_hash('admin-test-password'),'admin'))
            execute('INSERT INTO companies(name,industry,description) VALUES(?,?,?)',('Demo','IT','Demo'))
            execute('INSERT INTO jobs(company_id,title,location,job_type,salary,description,min_cgpa,max_backlogs,branches,graduation_year,deadline) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(1,'Engineer','Remote','Full-time','5 LPA','Test',7,0,'CSE',2027,(date.today()+timedelta(days=30)).isoformat()))
            get_db().commit()
        self.client=app.test_client()
    def tearDown(self):
        app.config.update(self.old); self.temp.cleanup()
    def post(self,url,**data):
        with self.client.session_transaction() as session:
            if 'csrf' not in session: session['csrf']='test-csrf'
            data['csrf_token']=session['csrf']
        return self.client.post(url,data=data,follow_redirects=True)
    def test_full_flow(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertIn(b'Invalid form token',self.client.post('/register',data={}).data)
        self.assertIn(b'Account created',self.post('/register',name='Student',email='student@example.com',password='test-student-password').data)
        self.assertEqual(self.post('/login',email='student@example.com',password='test-student-password').status_code,200)
        self.assertEqual(self.client.get('/admin/students').status_code,403)
        self.assertIn(b'Not eligible',self.client.get('/jobs').data)
        self.assertIn(b'Profile updated',self.post('/profile',roll_no='S001',branch='CSE',graduation_year=2027,cgpa=8,backlogs=0,phone='').data)
        self.assertIn(b'Resume uploaded',self.post('/resume',resume=(BytesIO(b'%PDF-1.4\n%%EOF'),'test.pdf')).data)
        self.assertIn(b'Application submitted',self.post('/jobs/1/apply').data)
        self.assertIn(b'already applied',self.post('/jobs/1/apply').data)
        self.assertEqual(self.client.get('/resume/1').status_code,403)
        self.post('/logout')
        self.assertEqual(self.post('/login',email='admin@example.com',password='admin-test-password').status_code,200)
        for path in ['/admin/students','/admin/companies','/admin/jobs','/applications','/admin/placements']:
            self.assertEqual(self.client.get(path).status_code,200,path)
        self.assertIn(b'Application status updated',self.post('/admin/applications/1',status='Selected').data)
        self.assertIn(b'Engineer',self.client.get('/admin/placements').data)
        self.assertEqual(self.client.get('/resume/2').status_code,200)
        self.post('/logout')
        self.post('/login',email='student@example.com',password='test-student-password')
        self.assertIn(b'Selected',self.client.get('/applications').data)
