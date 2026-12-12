import sqlite3
import bcrypt
import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(APP_DIR)
DB_PATH = os.path.join(PROJECT_ROOT, "roadwatch_users_copy.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create user table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT UNIQUE,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'citizen'
    )
    """)

    # Insert default admin user if not exists
    admin_username = "admin"
    admin_email = "admin@example.com"
    admin_password = "AdminPass123"   # <-- you can change this
    admin_role = "admin"

    # Hash the password with bcrypt
    hashed_pw = bcrypt.hashpw(admin_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    cursor.execute("SELECT * FROM user WHERE username=? OR email=?", (admin_username, admin_email))
    existing_admin = cursor.fetchone()

    if not existing_admin:
        cursor.execute("SELECT COUNT(*) FROM user")
        count = cursor.fetchone()[0] + 1
        user_id = f"USR{count:06d}"

        cursor.execute("""
        INSERT INTO user (user_id, username, email, password, role)
        VALUES (?, ?, ?, ?, ?)
        """, (user_id, admin_username, admin_email, hashed_pw, admin_role))
        conn.commit()
        print("Admin user created successfully")
    else:
        print("Admin user already exists")

    conn.close()

if __name__ == "__main__":
    init_db()