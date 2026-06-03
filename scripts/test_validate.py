import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from db import validate_user

users = [
    ('admin','admin123','Administrator','CITY OF TSHWANE'),
    ('john_doe','john123','Officer','WESTRAND'),
    ('Bokang','boks123','Supervisor','CITY OF JOHANNESBURG'),
]

for u,p,c,d in users:
    user = validate_user(u,p,c,d)
    print(f"{u} -> {'OK' if user else 'FAIL'}")
