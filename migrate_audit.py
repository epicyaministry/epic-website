# Import database modules
import sqlite3
from database import DATABASE_PATH, DEMO_MODE


# Create the administrative audit history table
def migrate_audit():

    # Protect the demonstration database
    if DEMO_MODE:
        raise RuntimeError("Migration unavailable in demo mode.")

    # Connect to the existing EPIC database
    connection = sqlite3.connect(DATABASE_PATH)

    try:

        # Begin a protected transaction
        connection.execute("BEGIN IMMEDIATE")

        # Create the audit history table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id INTEGER NOT NULL,
                actor_username TEXT NOT NULL,
                target_id INTEGER NOT NULL,
                target_username TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at DATETIME NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Index account history for faster searches
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_target
            ON audit_logs(target_id, created_at)
        """)

        # Save the database changes
        connection.commit()

        print("Audit history table created successfully.")

    except sqlite3.Error:

        # Undo incomplete changes
        connection.rollback()
        raise

    finally:

        connection.close()


# Run the migration directly
if __name__ == "__main__":
    migrate_audit()