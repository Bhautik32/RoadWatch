import sqlite3
import bcrypt
import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(APP_DIR)
DB_PATH = os.path.join(PROJECT_ROOT, "roadwatch_users_copy.db")

def register_user(username, email, password, role="citizen"):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Generate user_id
    cursor.execute("SELECT COUNT(*) FROM user")
    count = cursor.fetchone()[0] + 1
    user_id = f"USR{count:06d}"

    # Hash password
    hashed_pw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    try:
        cursor.execute("""
        INSERT INTO user (user_id, username, email, password, role)
        VALUES (?, ?, ?, ?, ?)
        """, (user_id, username, email, hashed_pw, role))
        conn.commit()
        return True, "Registration successful!"
    except sqlite3.IntegrityError:
        return False, "Username or email already exists."
    finally:
        conn.close()

def authenticate_user(login_input, password_input):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT username, email, role, password 
        FROM user 
        WHERE username = ? OR email = ?
    """, (login_input, login_input))

    result = cursor.fetchone()
    conn.close()

    if result:
        username, email, role, hashed_pw = result
        if bcrypt.checkpw(password_input.encode("utf-8"), hashed_pw.encode("utf-8")):
            return True, (username, email, role)
    return False, None
