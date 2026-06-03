import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from db import validate_user, get_db_connection

# Check validate_user with and without district
print('Checking validate_user for admin:')
print('No district:', 'OK' if validate_user('admin','admin123','Administrator','') else 'FAIL')
print('With district CITY OF TSHWANE:', 'OK' if validate_user('admin','admin123','Administrator','CITY OF TSHWANE') else 'FAIL')

# Show stored DB row
conn = get_db_connection()
cur = conn.cursor()
cur.execute('SELECT ID, Username, Password, Credentials, District FROM Users WHERE LOWER(Username)=LOWER(%s)', ('admin',))
print('DB row:', cur.fetchone())
cur.close()
conn.close()
