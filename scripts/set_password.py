import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from auth_utils import hash_password
import mysql.connector
from config import DB_CONFIG

username = 'Bokang'
new_pw = 'Boks123'

h = hash_password(new_pw)
conn = mysql.connector.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute("UPDATE Users SET Password = %s WHERE LOWER(Username) = LOWER(%s)", (h, username))
conn.commit()
cur.execute("SELECT ID, Username, Password, Credentials, District FROM Users WHERE LOWER(Username)=LOWER(%s)", (username,))
row = cur.fetchone()
print('Updated row:')
print(row)
cur.close()
conn.close()
