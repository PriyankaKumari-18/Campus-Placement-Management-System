import os
import sqlite3
from pathlib import Path
from flask import current_app, g

def get_db():
    if 'db' not in g:
        if current_app.config['DB_ENGINE'] == 'sqlite':
            db = sqlite3.connect(current_app.config['SQLITE_PATH'])
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA foreign_keys=ON')
        else:
            import pymysql
            db = pymysql.connect(host=os.getenv('DB_HOST','localhost'),
                port=int(os.getenv('DB_PORT','3306')), user=os.getenv('DB_USER','placement_app'),
                password=os.getenv('DB_PASSWORD',''), database=os.getenv('DB_NAME','campus_placement'),
                charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)
        g.db = db
    return g.db

def query(sql, params=(), one=False):
    db = get_db()
    if current_app.config['DB_ENGINE'] == 'mysql':
        sql = sql.replace('?', '%s')
    with_cursor = db.cursor()
    try:
        with_cursor.execute(sql, params)
        rows = [dict(r) for r in with_cursor.fetchall()]
        return (rows[0] if rows else None) if one else rows
    finally:
        with_cursor.close()

def execute(sql, params=()):
    db = get_db()
    if current_app.config['DB_ENGINE'] == 'mysql':
        sql = sql.replace('?', '%s')
    cursor = db.cursor()
    try:
        cursor.execute(sql, params)
        return cursor.lastrowid
    finally:
        cursor.close()

def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_sqlite():
    get_db().executescript(Path(__file__).with_name('database_sqlite.sql').read_text())
