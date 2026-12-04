# Import database and file management libraries
import sqlite3
from pathlib import Path

# Define the private database location
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "instance" / "epic.db"


# Create and initialize the database
def initialize_database():

    # Create the private instance folder
    DATABASE_PATH.parent.mkdir(exist_ok=True)

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)

    # Create a cursor to execute SQL commands
    cursor = connection.cursor()

    # Create the members table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            phone TEXT NOT NULL,
            age INTEGER NOT NULL CHECK(age BETWEEN 18 AND 35),
            city TEXT,
            language TEXT NOT NULL,
            parish TEXT,
            referral TEXT,
            expectations TEXT,
            consent INTEGER NOT NULL CHECK(consent = 1),
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Save changes and close the connection
    connection.commit()
    connection.close()

    print("EPIC database initialized successfully!")


# Run database initialization
if __name__ == "__main__":
    initialize_database()