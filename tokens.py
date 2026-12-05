# Import security and database modules
import secrets
import hashlib
import sqlite3

from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta, timezone
from database import DATABASE_PATH


# Token expiration settings
TOKEN_EXPIRATIONS = {
    "activation": timedelta(hours=48),
    "password_reset": timedelta(minutes=30)
}


# Convert a token into a secure SHA-256 hash
def hash_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# Generate a secure account token
def generate_token(server_id, purpose):

    # Validate the token purpose
    if purpose not in TOKEN_EXPIRATIONS:
        raise ValueError("Invalid token purpose.")

    # Generate a cryptographically secure random token
    token = secrets.token_urlsafe(32)

    # Hash the token before storing it
    token_hash = hash_token(token)

    # Calculate creation and expiration times in UTC
    now = datetime.now(timezone.utc)

    expires_at = now + TOKEN_EXPIRATIONS[purpose]

    now_string = now.strftime("%Y-%m-%d %H:%M:%S")

    expiration_string = expires_at.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)

    try:

        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")

        # Verify that the account is eligible
        server = connection.execute("""
            SELECT status
            FROM servers
            WHERE id = ?
        """, (server_id,)).fetchone()

        required_status = (
            "invited" if purpose == "activation"
            else "active"
        )

        if not server or server[0] != required_status:
            raise ValueError("Account is not eligible.")

        # Invalidate previous tokens of the same purpose
        connection.execute("""
            UPDATE account_tokens
            SET used_at = ?
            WHERE server_id = ?
            AND purpose = ?
            AND used_at IS NULL
        """, (now_string, server_id, purpose))

        # Store the new hashed token
        connection.execute("""
            INSERT INTO account_tokens (
                server_id,
                token_hash,
                purpose,
                expires_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            server_id,
            token_hash,
            purpose,
            expiration_string
        ))

        connection.commit()

        # Return the original token for the email link
        return token

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# Validate an activation or password reset token
def validate_token(token, purpose):

    if purpose not in TOKEN_EXPIRATIONS:
        return None

    if not token or len(token) > 128:
        return None

    token_hash = hash_token(token)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Retrieve a valid, unused and unexpired token
        record = connection.execute("""
            SELECT
                account_tokens.id AS token_id,
                account_tokens.server_id,
                servers.first_name,
                servers.last_name,
                servers.username,
                servers.email,
                servers.status
            FROM account_tokens
            JOIN servers
                ON servers.id = account_tokens.server_id
            WHERE account_tokens.token_hash = ?
            AND account_tokens.purpose = ?
            AND account_tokens.used_at IS NULL
            AND account_tokens.expires_at > CURRENT_TIMESTAMP
        """, (token_hash, purpose)).fetchone()

        if not record:
            return None

        # Verify the account's current status
        if purpose == "activation":
            if record["status"] != "invited":
                return None

        if purpose == "password_reset":
            if record["status"] != "active":
                return None

        return dict(record)

    finally:

        connection.close()

# Activate a server account using a valid invitation
def activate_account(token, password):

    # Validate the submitted information
    if not token or len(token) > 128:
        return False

    if not 12 <= len(password) <= 128:
        return False

    # Securely hash the token and password
    token_hash = hash_token(token)
    password_hash = generate_password_hash(password)

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        connection.execute("PRAGMA foreign_keys = ON")

        # Prevent simultaneous use of the same invitation
        connection.execute("BEGIN IMMEDIATE")

        # Verify the invitation again inside the transaction
        record = connection.execute("""
            SELECT
                account_tokens.id AS token_id,
                account_tokens.server_id
            FROM account_tokens
            JOIN servers
                ON servers.id = account_tokens.server_id
            WHERE account_tokens.token_hash = ?
            AND account_tokens.purpose = 'activation'
            AND account_tokens.used_at IS NULL
            AND account_tokens.expires_at > CURRENT_TIMESTAMP
            AND servers.status = 'invited'
        """, (token_hash,)).fetchone()

        if not record:
            connection.rollback()
            return False

        # Save the password and activate the account
        connection.execute("""
            UPDATE servers
            SET password_hash = ?,
                status = 'active'
            WHERE id = ?
            AND status = 'invited'
        """, (
            password_hash,
            record["server_id"]
        ))

        # Invalidate all remaining tokens for this account
        connection.execute("""
            UPDATE account_tokens
            SET used_at = CURRENT_TIMESTAMP
            WHERE server_id = ?
            AND used_at IS NULL
        """, (record["server_id"],))

        # Save both changes together
        connection.commit()

        return True

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

# Reset a server's password using a valid recovery token
def reset_password(token, password):

    # Validate the submitted information
    if not token or len(token) > 128:
        return False

    if not 12 <= len(password) <= 128:
        return False

    # Securely hash the token and new password
    token_hash = hash_token(token)
    password_hash = generate_password_hash(password)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        connection.execute("PRAGMA foreign_keys = ON")

        # Prevent simultaneous use of the same token
        connection.execute("BEGIN IMMEDIATE")

        # Verify that the recovery token is still valid
        record = connection.execute("""
            SELECT
                account_tokens.id AS token_id,
                account_tokens.server_id
            FROM account_tokens
            JOIN servers
                ON servers.id = account_tokens.server_id
            WHERE account_tokens.token_hash = ?
            AND account_tokens.purpose = 'password_reset'
            AND account_tokens.used_at IS NULL
            AND account_tokens.expires_at > CURRENT_TIMESTAMP
            AND servers.status = 'active'
        """, (token_hash,)).fetchone()

        if not record:

            connection.rollback()
            return False

        # Replace the password and invalidate previous sessions
        connection.execute("""
            UPDATE servers
            SET password_hash = ?,
                session_version = session_version + 1
            WHERE id = ?
            AND status = 'active'
        """, (
            password_hash,
            record["server_id"]
        ))

        # Invalidate all remaining account tokens
        connection.execute("""
            UPDATE account_tokens
            SET used_at = CURRENT_TIMESTAMP
            WHERE server_id = ?
            AND used_at IS NULL
        """, (record["server_id"],))

        # Save both changes together
        connection.commit()

        return True

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()