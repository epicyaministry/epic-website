# Import database testing tools
import sqlite3
import tempfile
from pathlib import Path
import database

# Create an isolated temporary database
with tempfile.TemporaryDirectory() as temporary_folder:

    # Redirect initialization to the temporary database
    database.DATABASE_PATH = (
        Path(temporary_folder) / "epic_test.db"
    )

    # Initialize the fresh database
    database.initialize_database()

    # Connect to the test database
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        # Retrieve all database tables
        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        actual_tables = {table[0] for table in tables}

        # Define the required EPIC tables
        expected_tables = {
            "members",
            "servers",
            "committees",
            "server_committees",
            "account_tokens",
            "audit_logs"
        }

        # Verify that every required table exists
        for table in sorted(expected_tables):

            if table in actual_tables:
                print(f"PASS: {table}")
            else:
                raise AssertionError(f"Missing table: {table}")

        # Verify that all seven committees were created
        committee_count = connection.execute("""
            SELECT COUNT(*) FROM committees
        """).fetchone()[0]

        assert committee_count == 7

        print("PASS: All seven committees initialized")
        print("SUCCESS: Fresh database verification passed!")

    finally:
        connection.close()

# The temporary database is automatically removed
