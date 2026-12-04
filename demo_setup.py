import os
import sqlite3

from werkzeug.security import generate_password_hash
from database import DATABASE_PATH, DEMO_MODE, initialize_database


# Initialize the online demonstration environment
def initialize_demo():

    # Never modify the local development database
    if not DEMO_MODE:
        return

    # Retrieve credentials securely from Render
    username = os.getenv("DEMO_ADMIN_USERNAME", "").strip().lower()
    password = os.getenv("DEMO_ADMIN_PASSWORD", "")

    # Reject missing or weak credentials
    if not username or len(password) < 16:
        raise RuntimeError("Invalid demo administrator credentials.")

    # Create the demonstration database and tables
    initialize_database()

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")

        # Create or update the demonstration administrator
        connection.execute("""
            INSERT INTO servers (
                first_name,
                last_name,
                username,
                email,
                password_hash,
                role,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                username = excluded.username,
                password_hash = excluded.password_hash,
                role = excluded.role,
                status = excluded.status
        """, (
            "EPIC",
            "Demo",
            username,
            "demo@example.com",
            generate_password_hash(password),
            "administrator",
            "active"
        ))

        connection.commit()

        print("EPIC demonstration database initialized successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# Allow initialization from the terminal
if __name__ == "__main__":
    initialize_demo()