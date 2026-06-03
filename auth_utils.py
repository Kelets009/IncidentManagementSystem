from werkzeug.security import generate_password_hash, check_password_hash

# =========================
# PASSWORD HASHING
# =========================
def hash_password(plain_password: str) -> str:
    """
    Hash a plain text password before storing in MySQL.
    Returns a hashed password string using PBKDF2-SHA256.
    """
    return generate_password_hash(plain_password, method='pbkdf2:sha256')


# =========================
# PASSWORD VERIFICATION
# =========================
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Check if entered password matches stored hashed password.
    Returns True if correct, False otherwise.
    """
    return check_password_hash(hashed_password, plain_password)
