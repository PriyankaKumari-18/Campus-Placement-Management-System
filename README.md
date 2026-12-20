[[# PlacementHub - Campus Placement Management System](https://priyankacodes.pythonanywhere.com/?utm_source=chatgpt.com)

A full-stack campus recruitment portfolio project using Python, Flask, MySQL, HTML, CSS, JavaScript, Bootstrap 5 and Chart.js. SQLite is an optional local demonstration mode.

<img width="1897" height="856" alt="Screenshot 2026-12-19 202210" src="https://github.com/user-attachments/assets/34c87a47-079e-4776-87f8-53c169cd849f" />
<img width="1892" height="857" alt="Screenshot 2026-12-19 202125" src="https://github.com/user-attachments/assets/ffb676ad-6cac-4aaf-9451-81aba1d705c9" />

## Windows + VS Code (quickest setup)

1. Install Python 3.10+ from https://www.python.org/downloads/ (select **Add Python to PATH**), and VS Code from https://code.visualstudio.com/.
2. Extract the ZIP. Open the **Campus-Placement-System** folder in VS Code using File > Open Folder.
3. Open Terminal > New Terminal. In PowerShell, run:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   The commands use the virtual environment directly, so PowerShell activation is not needed.
4. Open the new `.env` file in VS Code. Set `DB_ENGINE=sqlite` for the quick demo. Generate a secret:

   ```powershell
   .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
   ```

   Copy the printed value into `SECRET_KEY` in .env. Keep it private.
5. Initialize the database, create the admin, and add sample job listings:

   ```powershell
   .\.venv\Scripts\python.exe -m flask --app app init-db
   .\.venv\Scripts\python.exe -m flask --app app create-admin
   .\.venv\Scripts\python.exe -m flask --app app seed-demo
   ```

   Create-admin asks for name, email and a password (10+ characters); password input is hidden.
6. Start the application:

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

7. Open **http://127.0.0.1:5000** in your browser. Register a student account, or sign in with your admin credentials. Stop the server with Ctrl+C.

## MySQL setup (recommended for your resume)

Install MySQL Community Server and MySQL Workbench from https://dev.mysql.com/downloads/. Make sure the MySQL service is running. Connect through Workbench with your local administrator account.

1. Open `database.sql` in Workbench, then execute the entire script. It creates the database and five tables.
2. Open a new SQL tab and execute the following, replacing the example password with your own strong password. Use a fresh account name if it already exists.

   ```sql
   CREATE USER 'placement_app'@'localhost' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
   GRANT SELECT, INSERT, UPDATE, DELETE ON campus_placement.* TO 'placement_app'@'localhost';
   ```

3. In .env set these values, using the password from step 2:

   ```dotenv
   DB_ENGINE=mysql
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=placement_app
   DB_PASSWORD=YOUR_STRONG_PASSWORD
   DB_NAME=campus_placement
   ```

   Leave the generated SECRET_KEY in place. Quote passwords containing whitespace or # in .env.
4. Run create-admin and seed-demo again for the MySQL database, then run app.py. Do not run init-db for MySQL. Data created in SQLite does not automatically transfer to MySQL.

## How to demonstrate the project

**Student:** Register, log in, complete academic profile (branch, CGPA, graduation year, roll number, backlogs), upload PDF resume, browse jobs, check eligibility, apply, and track status. Demo jobs are fictional and target the next calendar year's graduating batch, printed by seed-demo.

**Admin:** Sign in using the account created with create-admin. Add/edit companies, create/edit/deactivate jobs, set criteria, manage academic records, review applications, download resumes, update application status, view analytics, and export selected placement records as CSV. Sign out and sign in as the student to verify status changes.

Eligibility requires a complete profile, eligible branch, graduation year, sufficient CGPA, acceptable active backlog count, a PDF resume, and an open listing. The backend checks all conditions again when applying. Selected applications serve as placement records; one student may have multiple offers, but dashboard placement counts use distinct student IDs.

## Source structure

```
Campus-Placement-System/
  app.py                 Flask routes, views, CLI and sessions
  db.py                  Database connection and parameter binding
  rules.py               Eligibility rules and allowed statuses
  database.sql           MySQL schema
  database_sqlite.sql    Optional SQLite schema
  requirements.txt
  .env.example
  .gitignore
  templates/             Jinja HTML templates
  static/css/style.css   Responsive purple-blue theme and dark mode
  static/js/script.js    Search, filters, theme, CSV export
  tests/                 Unit, schema and Flask integration tests
```

## Tests

From your VS Code terminal after installing dependencies:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests use temporary SQLite databases; they do not touch your normal MySQL or SQLite data.

## GitHub

Upload the extracted source files (including .gitignore, .env.example, templates and static) to a new repository. Never upload .env, .venv, instance, uploaded resumes or database files. GitHub stores your code; it does not automatically run a Flask/MySQL backend. For a portfolio, add screenshots of your own working demo.

## Troubleshooting

- **python not recognized:** reinstall Python with Add Python to PATH, then restart VS Code. Try `py -m venv .venv` if needed.
- **Access denied for MySQL user:** check the username, password, host, and database grants.
- **Unknown database / table:** execute database.sql in MySQL Workbench, or run init-db in SQLite mode.
- **No eligible jobs:** check graduation year, branch, CGPA, active backlogs, deadline, and uploaded resume.
- **Bootstrap/Chart.js not loaded:** the project uses pinned CDN scripts/styles, which need internet. Core custom styles and chart totals remain available offline.
- **Invalid form token:** reload the page; the session may have expired or changed.
- **Port occupied:** run `python -m flask --app app run --port 5001` using the virtual environment's Python executable.

## Security and limitations

Passwords are hashed with Werkzeug, admins are CLI-created, protected routes check roles, write forms have CSRF tokens, queries use parameters, resume downloads are authorized, PDF files have size/type-signature checks, and cookies are HttpOnly/SameSite. PDF checking is not a full malware scan. Resume downloads always use the current uploaded resume, not a historical snapshot. Application statuses can be changed directly by authorized admins; this is not a formal approval workflow or immutable audit log. The demo is designed for local portfolio use, not production. Before deployment add HTTPS, stable secret management, login rate limiting, email verification/password reset, malware scanning, data retention policies, backups, database migration tooling, and a production WSGI server. No real employment offers are represented by seed data.

Validation in the creation environment: Python compile check, JavaScript syntax check, Jinja template compilation, standalone eligibility/schema tests. The environment could not install Flask/PyMySQL or run a MySQL server; full HTTP integration tests are included but need to be run after installing dependencies. See TEST_RESULTS.txt for the exact checks.
