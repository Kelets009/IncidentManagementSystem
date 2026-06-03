import mysql.connector
from config import DB_CONFIG
from auth_utils import hash_password, verify_password


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def is_hashed_password(password: str) -> bool:
    return isinstance(password, str) and password.startswith('pbkdf2:sha256:')


def migrate_plaintext_passwords(cursor):
    cursor.execute("SELECT ID, Password FROM Users")
    for user_id, password in cursor.fetchall():
        if password and not is_hashed_password(password):
            cursor.execute(
                "UPDATE Users SET Password = %s WHERE ID = %s",
                (hash_password(password), user_id)
            )


def validate_user(username, password, credentials, district):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if district:
        query = """
            SELECT *
            FROM Users
            WHERE LOWER(Username) = LOWER(%s)
            AND LOWER(Credentials) = LOWER(%s)
            AND District = %s
        """
        params = (username, credentials, district)
    else:
        query = """
            SELECT *
            FROM Users
            WHERE LOWER(Username) = LOWER(%s)
            AND LOWER(Credentials) = LOWER(%s)
        """
        params = (username, credentials)

    cursor.execute(query, params)
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user and verify_password(password, user['Password']):
        return user
    return None


def ensure_database_and_tables():
    db_settings = DB_CONFIG.copy()
    database_name = db_settings.pop('database')

    conn = mysql.connector.connect(**db_settings)
    cursor = conn.cursor()
    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conn.commit()
    cursor.close()
    conn.close()

    db_settings['database'] = database_name
    conn = mysql.connector.connect(**db_settings)
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS Users (
            ID INT AUTO_INCREMENT PRIMARY KEY,
            Username VARCHAR(255) NOT NULL UNIQUE,
            Password VARCHAR(255) NOT NULL,
            Credentials VARCHAR(255) NOT NULL,
            District VARCHAR(100) DEFAULT NULL
        )
        """
    )
    cursor.execute("SHOW COLUMNS FROM Users LIKE 'District'")
    if cursor.fetchone() is None:
        cursor.execute("ALTER TABLE Users ADD COLUMN District VARCHAR(100) DEFAULT NULL")
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS hospital_tracker (
            id INT AUTO_INCREMENT PRIMARY KEY,
            incident VARCHAR(255),
            district VARCHAR(255),
            station VARCHAR(255),
            billing_class VARCHAR(255),
            capture_date VARCHAR(255),
            prf_filename VARCHAR(255),
            downloaded VARCHAR(10)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS IncidentResponds (
            ID INT AUTO_INCREMENT PRIMARY KEY,
            incident VARCHAR(255),
            District VARCHAR(100) NOT NULL,
            Stations VARCHAR(100) NOT NULL,
            BillingClass VARCHAR(100) NOT NULL,
            Date DATETIME NOT NULL,
            PDF VARCHAR(255),
            Downloaded VARCHAR(10) DEFAULT 'no'
        )
        """
    )
    cursor.execute("SHOW COLUMNS FROM IncidentResponds LIKE 'incident'")
    if cursor.fetchone() is None:
        cursor.execute("ALTER TABLE IncidentResponds ADD COLUMN incident VARCHAR(255)")
    cursor.execute("SHOW COLUMNS FROM IncidentResponds LIKE 'Downloaded'")
    if cursor.fetchone() is None:
        cursor.execute("ALTER TABLE IncidentResponds ADD COLUMN Downloaded VARCHAR(10) DEFAULT 'no'")

    cursor.execute("SELECT COUNT(*) FROM Users")
    total_users = cursor.fetchone()[0]
    if total_users == 0:
        cursor.executemany(
            "INSERT INTO Users (Username, Password, Credentials, District) VALUES (%s, %s, %s, %s)",
            [
                ('hospital2026', hash_password('GAUTENGEMS'), 'Administrator', None),
                ('supervisor', hash_password('GAUTENGEMS'), 'Supervisor', None),
                ('ems_tshwane', hash_password('GAUTENGEMS'), 'Officer', 'CITY OF TSHWANE'),
                ('ems_westrand', hash_password('GAUTENGEMS'), 'Officer', 'WESTRAND'),
                ('ems_coj', hash_password('GAUTENGEMS'), 'Officer', 'CITY OF JOHANNESBURG'),
                ('ems_ekurhuleni', hash_password('GAUTENGEMS'), 'Officer', 'CITY OF EKURHULENI'),
                ('ems_sedibeng', hash_password('GAUTENGEMS'), 'Officer', 'SEDIBENG')
            ]
        )
    else:
        migrate_plaintext_passwords(cursor)

    conn.commit()
    cursor.close()
    conn.close()


ensure_database_and_tables()
