# Import authentication and database libraries
import sqlite3

from flask_login import LoginManager, UserMixin
from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)

from database import DATABASE_PATH


# Initialize Flask-Login
login_manager = LoginManager()

# Redirect unauthorized users to the login page
login_manager.login_view = "server_login"

# Message displayed when authentication is required
login_manager.login_message = "Please sign in to continue."


# Dummy hash to reduce username enumeration through timing
DUMMY_HASH = generate_password_hash(
    "epic-invalid-account-placeholder"
)


# Represent an authenticated EPIC server
class Server(UserMixin):

    def __init__(self, row):

        self.id = row["id"]
        self.first_name = row["first_name"]
        self.last_name = row["last_name"]
        self.username = row["username"]
        self.email = row["email"]
        self.role = row["role"]
        self.status = row["status"]
        # Current account session version
        self.session_version = row["session_version"]

    @property
    def is_active(self):

        return self.status == "active"

    @property
    def full_name(self):

        return f"{self.first_name} {self.last_name}"


# Create a reusable database connection
def get_db_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# Retrieve the current server during each request
@login_manager.user_loader
def load_server(server_id):

    connection = get_db_connection()

    try:

        row = connection.execute("""
            SELECT *
            FROM servers
            WHERE id = ?
            AND status = 'active'
        """, (server_id,)).fetchone()

        if row:

            return Server(row)

        return None

    finally:

        connection.close()


# Verify username and password
def authenticate_server(username, password):

    username = username.strip().lower()

    # Reject excessively long credentials
    if len(username) > 150 or len(password) > 256:

        return None

    connection = get_db_connection()

    try:

        row = connection.execute("""
            SELECT *
            FROM servers
            WHERE username = ?
        """, (username,)).fetchone()

        # Verify a hash even if the account does not exist
        stored_hash = (
            row["password_hash"]
            if row and row["password_hash"]
            else DUMMY_HASH
        )

        valid_password = check_password_hash(
            stored_hash,
            password
        )

        # Reject nonexistent or inactive accounts
        if not row or row["status"] != "active":

            return None

        # Reject missing or incorrect passwords
        if not row["password_hash"] or not valid_password:

            return None

        # Return the authenticated server
        return Server(row)

    finally:

        connection.close()