import sqlite3
import unittest
from datetime import date
from pathlib import Path
from rules import eligibility

class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.student=dict(roll_no='S001',branch='CSE',cgpa=7.5,backlogs=0,graduation_year=2027,resume_file='resume.pdf')
        self.job=dict(active=1,deadline='2027-12-31',min_cgpa=7.5,max_backlogs=0,branches='CSE,IT',graduation_year=2027)
        self.today=date(2027,1,1)
    def test_boundary_eligible(self):
        self.assertEqual(eligibility(self.student,self.job,self.today),[])
    def test_incomplete(self):
        self.assertIn('Complete your academic profile.',eligibility({},self.job,self.today))
    def test_missing_resume(self):
        self.student['resume_file']=None
        self.assertIn('Upload your PDF resume.',eligibility(self.student,self.job,self.today))
    def test_independent_criteria(self):
        self.student.update(cgpa=6,backlogs=1,branch='ME',graduation_year=2028)
        self.assertEqual(len(eligibility(self.student,self.job,self.today)),4)
    def test_closed(self):
        self.job['active']=0
        self.assertIn('Applications are closed.',eligibility(self.student,self.job,self.today))
    def test_expired(self):
        self.job['deadline']='2026-01-01'
        self.assertIn('Applications are closed.',eligibility(self.student,self.job,self.today))
    def test_all_branches(self):
        self.job['branches']='All'
        self.student['branch']='ME'
        self.assertEqual(eligibility(self.student,self.job,self.today),[])

class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript(Path('database_sqlite.sql').read_text())
        self.db.execute("INSERT INTO users(id,name,email,password_hash) VALUES(1,'Test','test@example.com','hash')")
        self.db.execute('INSERT INTO students(user_id) VALUES(1)')
        self.db.execute("INSERT INTO companies(id,name,industry,description) VALUES(1,'Test company','IT','Test')")
        self.db.execute("INSERT INTO jobs(id,company_id,title,location,job_type,salary,description,min_cgpa,max_backlogs,branches,graduation_year,deadline) VALUES(1,1,'Engineer','Remote','Full-time','5 LPA','Test',6,0,'All',2027,'2027-12-31')")
        self.db.execute('INSERT INTO applications(student_id,job_id) VALUES(1,1)')
    def tearDown(self): self.db.close()
    def test_duplicate_application(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO applications(student_id,job_id) VALUES(1,1)')
    def test_default_status_and_update(self):
        self.assertEqual(self.db.execute('SELECT status FROM applications').fetchone()[0],'Applied')
        self.db.execute("UPDATE applications SET status='Selected'")
        self.assertEqual(self.db.execute('SELECT status FROM applications').fetchone()[0],'Selected')
    def test_invalid_status(self):
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("UPDATE applications SET status='Unknown'")
    def test_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute('DELETE FROM companies WHERE id=1')
if __name__=='__main__': unittest.main()
