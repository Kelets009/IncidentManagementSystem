import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import mysql.connector
from config import DB_CONFIG

conn = mysql.connector.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute('SELECT ID, Username, Password, Credentials, District FROM Users')
rows = cur.fetchall()
for r in rows:
    print(r)
cur.close()
conn.close()
