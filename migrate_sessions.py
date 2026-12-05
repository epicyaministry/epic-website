# Import database modules
import sqlite3
from database import DATABASE_PATH


# Add session versioning to existing server accounts
def migrate_sessions():

    connection = sqlite3.connect(DATABASE_PATH)

    try:

        # Begin a protected database transaction
        connection.execute("BEGIN IMMEDIATE")

        # Retrieve existing server table columns
        columns = connection.execute(
            "PRAGMA table_info(servers)"
        ).fetchall()

        column_names = [column[1] for column in columns]

        # Add the column only if it does not exist
        if "session_version" not in column_names:

            connection.execute("""
                ALTER TABLE servers
                ADD COLUMN session_version
                INTEGER NOT NULL DEFAULT 1
            """)

            connection.commit()

            print("Session version column added successfully.")

        else:

            connection.commit()

            print("Session version column already exists.")

    except Exception:

        # Undo changes if an error occurs
        connection.rollback()
        raise

    finally:

        connection.close()


# Run the migration
if __name__ == "__main__":
    migrate_sessions()