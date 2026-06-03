import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from db import validate_user

print('Testing Bokang with Officer role:')
print('Result:', 'OK' if validate_user('Bokang','boks123','Officer','CITY OF JOHANNESBURG') else 'FAIL')
