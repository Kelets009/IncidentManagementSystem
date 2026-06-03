import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import mysql.connector
from config import DB_CONFIG

conn = mysql.connector.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute("UPDATE Users SET Credentials = %s WHERE Username = %s", ('Officer', 'Bokang'))
conn.commit()
cur.execute("SELECT ID, Username, Credentials, District FROM Users WHERE Username = %s", ('Bokang',))
print(cur.fetchone())
cur.close()
conn.close()
