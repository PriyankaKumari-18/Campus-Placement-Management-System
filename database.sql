CREATE DATABASE IF NOT EXISTS campus_placement CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE campus_placement;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTO_INCREMENT,
 name VARCHAR(120) NOT NULL, email VARCHAR(190) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL, role VARCHAR(12) NOT NULL DEFAULT 'student',
 CHECK (role IN ('student','admin'))
);
CREATE TABLE IF NOT EXISTS students (
 user_id INTEGER PRIMARY KEY, roll_no VARCHAR(40) UNIQUE, branch VARCHAR(80),
 graduation_year INTEGER, cgpa DECIMAL(4,2), backlogs INTEGER, phone VARCHAR(30),
 resume_file VARCHAR(100), resume_name VARCHAR(255),
 FOREIGN KEY(user_id) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS companies (
 id INTEGER PRIMARY KEY AUTO_INCREMENT, name VARCHAR(120) NOT NULL UNIQUE,
 website VARCHAR(255), industry VARCHAR(100) NOT NULL, description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
 id INTEGER PRIMARY KEY AUTO_INCREMENT, company_id INTEGER NOT NULL,
 title VARCHAR(120) NOT NULL, location VARCHAR(120) NOT NULL, job_type VARCHAR(40) NOT NULL,
 salary VARCHAR(80) NOT NULL, description TEXT NOT NULL, min_cgpa DECIMAL(4,2) NOT NULL,
 max_backlogs INTEGER NOT NULL, branches VARCHAR(255) NOT NULL, graduation_year INTEGER NOT NULL,
 deadline DATE NOT NULL, active INTEGER NOT NULL DEFAULT 1,
 FOREIGN KEY(company_id) REFERENCES companies(id)
);
CREATE TABLE IF NOT EXISTS applications (
 id INTEGER PRIMARY KEY AUTO_INCREMENT, student_id INTEGER NOT NULL, job_id INTEGER NOT NULL,
 status VARCHAR(20) NOT NULL DEFAULT 'Applied', applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(student_id,job_id),
 FOREIGN KEY(student_id) REFERENCES students(user_id), FOREIGN KEY(job_id) REFERENCES jobs(id),
 CHECK (status IN ('Applied','Shortlisted','Interview','Selected','Rejected'))
);
