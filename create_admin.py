# Import required libraries
import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash
from database import DATABASE_PATH
from migrate_usernames import generate_username


# Create the first administrator account
def create_admin():

    # Collect administrator information
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    email = input("Email address: ").strip().lower()

    # Validate account information
    if not first_name or not last_name or "@" not in email:
        print("Invalid account information.")
        return

    # Request password without displaying it
    password = getpass("Password: ")
    confirmation = getpass("Confirm password: ")

    # Validate password length
    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    # Confirm passwords match
    if password != confirmation:
        print("Passwords do not match.")
        return

    # Securely hash the password
    password_hash = generate_password_hash(password)

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)

    try:

        connection.execute("PRAGMA foreign_keys = ON")

        # Prevent concurrent administrator creation
        connection.execute("BEGIN IMMEDIATE")

        # Check whether an administrator already exists
        existing_admin = connection.execute("""
            SELECT id FROM servers
            WHERE role = 'administrator'
        """).fetchone()

        if existing_admin:
            print("An administrator account already exists.")
            return

                # Generate a unique standardized username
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

                # Create the administrator account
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
        """, (
            first_name,
            last_name,
            username,
            email,
            password_hash,
            "administrator",
            "active"
        ))

        connection.commit()

        print("Administrator account created successfully!")
        print(f"Your username is: {username}")

    except sqlite3.IntegrityError:

        print("An account with this email already exists.")

    finally:

        connection.close()


# Execute the administrator creation script
if __name__ == "__main__":
    create_admin()