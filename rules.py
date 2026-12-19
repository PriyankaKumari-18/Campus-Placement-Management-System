"""Business rules shared by the web routes and standalone tests."""
from datetime import date

STATUSES = ('Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected')
BRANCHES = ('CSE', 'IT', 'ECE', 'EEE', 'ME', 'CE', 'BCA', 'MCA', 'Other')

def eligibility(student, job, today=None):
    today = today or date.today()
    reasons = []
    if not job['active'] or str(job['deadline']) < today.isoformat():
        reasons.append('Applications are closed.')
    if not student or any(student.get(k) is None or student.get(k) == '' for k in
                          ('roll_no', 'branch', 'cgpa', 'backlogs', 'graduation_year')):
        return reasons + ['Complete your academic profile.']
    if float(student['cgpa']) < float(job['min_cgpa']):
        reasons.append(f"Minimum CGPA: {job['min_cgpa']}.")
    if int(student['backlogs']) > int(job['max_backlogs']):
        reasons.append(f"Maximum backlogs: {job['max_backlogs']}.")
    allowed = [b.strip() for b in job['branches'].split(',')]
    if 'All' not in allowed and student['branch'] not in allowed:
        reasons.append('Your branch is not eligible.')
    if int(job['graduation_year']) != int(student['graduation_year']):
        reasons.append(f"Graduation year must be {job['graduation_year']}.")
    if not student.get('resume_file'):
        reasons.append('Upload your PDF resume.')
    return reasons
