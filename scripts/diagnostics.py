import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import mysql.connector
from config import DB_CONFIG
import auth_utils
import json
import urllib.request

print('--- Diagnostics start ---')
# DB connection
try:
    conn = mysql.connector.connect(**DB_CONFIG)
    print('DB: connected')
except Exception as e:
    print('DB: connection FAILED:', e)
    sys.exit(1)

cur = conn.cursor()
# List tables
cur.execute('SHOW TABLES')
print('\nTables:')
for r in cur.fetchall():
    print(' -', r[0])

# Describe Users
print('\nUsers table schema:')
cur.execute('DESCRIBE Users')
for r in cur.fetchall():
    print(' ', r)

# Describe IncidentResponds
print('\nIncidentResponds schema:')
cur.execute('DESCRIBE IncidentResponds')
for r in cur.fetchall():
    print(' ', r)

# Counts and samples
cur.execute('SELECT COUNT(*) FROM Users')
print('\nUsers count:', cur.fetchone()[0])
cur.execute("SELECT ID, Username, Password, Credentials, District FROM Users LIMIT 10")
print('\nSample Users:')
for r in cur.fetchall():
    print(' ', r[0], r[1], '(creds:', r[3]+')', 'district:', r[4])

cur.execute('SELECT COUNT(*) FROM IncidentResponds')
print('\nIncidentResponds count:', cur.fetchone()[0])
cur.execute("SELECT ID, incident, District, Stations, BillingClass, Date, PDF, Downloaded FROM IncidentResponds ORDER BY ID DESC LIMIT 10")
rows = cur.fetchall()
print('\nSample IncidentResponds:')
for r in rows:
    print(' ', r)

# Check uploads folder
uploads = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')
print('\nUploads folder:', uploads)
if os.path.exists(uploads):
    files = os.listdir(uploads)
    if not files:
        print(' No files in uploads')
    else:
        print(' Files in uploads:')
        for f in files:
            p = os.path.join(uploads, f)
            try:
                size = os.path.getsize(p)
                print('  -', f, size, 'bytes')
            except Exception as e:
                print('  -', f, 'exists but size check failed:', e)
else:
    print(' Uploads directory does not exist')

# Cross-check PDFs from IncidentResponds
print('\nChecking PDFs referenced in IncidentResponds:')
for r in rows:
    pdf = r[6]
    if pdf:
        p = os.path.join(uploads, pdf)
        print(' ', pdf, '->', 'exists' if os.path.exists(p) else 'MISSING')

# Check app /db_status endpoint
print('\nChecking app /db_status endpoint (http://127.0.0.1:5000/db_status)')
try:
    resp = urllib.request.urlopen('http://127.0.0.1:5000/db_status', timeout=5)
    body = resp.read().decode('utf-8', errors='replace')
    print(' /db_status:', resp.getcode(), body)
except Exception as e:
    print(' /db_status request failed:', e)

cur.close()
conn.close()
print('--- Diagnostics end ---')
