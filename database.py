# Import database and file management libraries
import sqlite3
import os
from pathlib import Path

# Define the private database location
BASE_DIR = Path(__file__).resolve().parent
# Enable demonstration mode only on Render
DEMO_MODE = (
    os.getenv("RENDER") == "true"
    and os.getenv("DEMO_MODE", "").lower() == "true"
)

# Keep demonstration and development databases separate
DATABASE_PATH = BASE_DIR / "instance" / (
    "epic_demo.db" if DEMO_MODE else "epic.db"
)

# Create and initialize the database
def initialize_database():

    # Create the private instance folder
    DATABASE_PATH.parent.mkdir(exist_ok=True)

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
        # Enforce relationships between database tables
    connection.execute("PRAGMA foreign_keys = ON")

    # Create a cursor to execute SQL commands
    cursor = connection.cursor()

    # Create the members table
        # Create the EPIC servers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS servers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            first_name TEXT NOT NULL,

            last_name TEXT NOT NULL,

            username TEXT NOT NULL COLLATE NOCASE UNIQUE,

            email TEXT NOT NULL COLLATE NOCASE UNIQUE,

            password_hash TEXT,

            role TEXT NOT NULL DEFAULT 'server'
                CHECK(role IN (
                    'administrator',
                    'coordinator',
                    'subcoordinator',
                    'server'
                )),

            status TEXT NOT NULL DEFAULT 'invited'
                CHECK(status IN (
                    'invited',
                    'active',
                    'inactive'
                )),

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Create the private servers account table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS servers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT,
            role TEXT NOT NULL DEFAULT 'server'
                CHECK(role IN (
                    'administrator',
                    'coordinator',
                    'subcoordinator',
                    'server'
                )),
            status TEXT NOT NULL DEFAULT 'invited'
                CHECK(status IN (
                    'invited',
                    'active',
                    'inactive'
                )),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

        # Create the EPIC committees table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS committees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
        # Connect servers to their assigned committees
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS server_committees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            server_id INTEGER NOT NULL,
            committee_id INTEGER NOT NULL,
            position TEXT NOT NULL DEFAULT 'server'
                CHECK(position IN (
                    'director',
                    'server'
                )),
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (server_id)
                REFERENCES servers(id) ON DELETE CASCADE,

            FOREIGN KEY (committee_id)
                REFERENCES committees(id) ON DELETE CASCADE,

            UNIQUE(server_id, committee_id)
        )
    """)

    # Define EPIC's existing committees and ministry roles
    epic_committees = [
        (
            "Secretary",
            "Membership records and administrative responsibilities."
        ),
        (
            "Treasury",
            "Financial management, budgets and fundraising."
        ),
        (
            "Social Media & Communications",
            "Communications, photography and digital content."
        ),
        (
            "Fellowship",
            "Community gatherings and social activities."
        ),
        (
            "Spiritual",
            "Prayer, spiritual formation and faith activities."
        ),
        (
            "Thursday",
            "Planning and coordinating Thursday activities."
        ),
        (
            "Assisting Members",
            "Supporting committees and ministry activities."
        )
    ]
    # Correct the Thursday committee name
    cursor.execute("""
        UPDATE committees
        SET name = 'Thursday'
        WHERE name = 'Invisday'
    """)

    # Rename Floater to Assisting Members
    cursor.execute("""
        UPDATE committees
        SET name = 'Assisting Members',
            description = 'Support other committees and assist with ministry activities as needed.'
        WHERE name = 'Floater'
    """)

    # Insert committees without creating duplicates
    cursor.executemany("""
        INSERT INTO committees (name, description)
        VALUES (?, ?)
        ON CONFLICT(name) DO NOTHING
    """, epic_committees)

    # Save changes and close the connection
    connection.commit()
    connection.close()

    print("EPIC database initialized successfully!")


# Run database initialization
if __name__ == "__main__":
    initialize_database()