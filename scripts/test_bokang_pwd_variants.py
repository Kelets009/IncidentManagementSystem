import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from db import validate_user

variants = ['boks123', 'Boks123']
for pw in variants:
    ok = validate_user('Bokang', pw, 'Officer', 'CITY OF JOHANNESBURG')
    print(pw, '->', 'OK' if ok else 'FAIL')
