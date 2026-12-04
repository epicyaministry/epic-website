# Import required libraries
import sqlite3
import re
import unicodedata
from database import DATABASE_PATH


# Generate a standardized username
def generate_username(first_name, last_name):

    name = f"{first_name}.{last_name}".lower()

    # Remove accents
    name = unicodedata.normalize("NFKD", name)
    name = name.encode("ascii", "ignore").decode("ascii")

    # Remove spaces and special characters
    return re.sub(r"[^a-z0-9.]", "", name)


# Update the existing servers table
def migrate_usernames():

    connection = sqlite3.connect(DATABASE_PATH)

    try:

        connection.execute("BEGIN IMMEDIATE")

        # Check existing database columns
        columns = connection.execute(
            "PRAGMA table_info(servers)"
        ).fetchall()

        column_names = [column[1] for column in columns]

        # Add username column if it does not exist
        if "username" not in column_names:

            connection.execute("""
                ALTER TABLE servers
                ADD COLUMN username TEXT COLLATE NOCASE
            """)

        # Retrieve accounts without usernames
        servers = connection.execute("""
            SELECT id, first_name, last_name
            FROM servers
            WHERE username IS NULL OR username = ''
        """).fetchall()

        # Generate usernames for existing accounts
        for server_id, first_name, last_name in servers:

            base_username = generate_username(
                first_name, last_name
            )

            username = base_username
            number = 2

            # Prevent duplicate usernames
            while connection.execute("""
                SELECT id FROM servers
                WHERE username = ?
            """, (username,)).fetchone():

                username = f"{base_username}{number}"
                number += 1

            # Save the generated username
            connection.execute("""
                UPDATE servers
                SET username = ?
                WHERE id = ?
            """, (username, server_id))

            print(f"Username created: {username}")

        # Enforce unique usernames
        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_servers_username
            ON servers(username COLLATE NOCASE)
        """)

        connection.commit()

        print("Username migration completed successfully!")

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


if __name__ == "__main__":
    migrate_usernames()