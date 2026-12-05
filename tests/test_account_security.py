# Import testing and database tools
import sqlite3
import pytest
import database
import auth
import app as epic_app

from werkzeug.security import generate_password_hash


# Prepare an isolated testing environment
@pytest.fixture
def client(tmp_path, monkeypatch):

    # Create a temporary database path
    test_database = tmp_path / "epic_test.db"

    # Redirect database connections to the test database
    monkeypatch.setattr(database, "DATABASE_PATH", test_database)
    monkeypatch.setattr(epic_app, "DATABASE_PATH", test_database)
    monkeypatch.setattr(auth, "DATABASE_PATH", test_database)

    # Configure Flask for testing
    monkeypatch.setitem(epic_app.app.config, "TESTING", True)
    monkeypatch.setitem(
        epic_app.app.config,
        "SECRET_KEY",
        "temporary-testing-secret"
    )

    # Keep CSRF protection enabled during testing
    monkeypatch.setitem(
        epic_app.app.config,
        "WTF_CSRF_ENABLED",
        True
    )

    # Initialize the temporary database
    database.initialize_database()

    # Create fictional test accounts
    connection = sqlite3.connect(test_database)

    try:

        connection.executemany("""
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
        """, [
            (
                "Test",
                "Administrator",
                "test.admin",
                "admin@example.com",
                generate_password_hash("TestAdminPassword123!"),
                "administrator",
                "active"
            ),
            (
                "Test",
                "Server",
                "test.server",
                "server@example.com",
                generate_password_hash("TestServerPassword123!"),
                "server",
                "active"
            )
        ])

        connection.commit()

    finally:
        connection.close()

    # Provide the Flask testing client
    with epic_app.app.test_client() as test_client:
        yield test_client


# Verify that the testing environment works
def test_environment(client):

    assert client.application.config["TESTING"] is True

    assert database.DATABASE_PATH.exists()

    assert database.DATABASE_PATH.name == "epic_test.db"

    assert client.application.config["WTF_CSRF_ENABLED"] is True

# Verify that unauthenticated users cannot deactivate accounts
def test_unauthenticated_deactivation(client):

    response = client.post(
        "/servers/admin/deactivate/2",
        follow_redirects=False
    )

    # Verify that the request redirects to login
    assert response.status_code == 302
    assert "/servers/login" in response.headers["Location"]

    # Verify that the account remains active
    with sqlite3.connect(database.DATABASE_PATH) as connection:

        status = connection.execute("""
            SELECT status
            FROM servers
            WHERE id = 2
        """).fetchone()[0]

    assert status == "active"


# Verify that unauthenticated users cannot view activity history
def test_unauthenticated_activity_history(client):

    response = client.get(
        "/servers/admin/activity",
        follow_redirects=False
    )

    assert response.status_code == 302
    assert "/servers/login" in response.headers["Location"]

# Verify that regular servers cannot deactivate accounts
def test_regular_server_deactivation(client):

    # Simulate an authenticated regular server
    with client.session_transaction() as session:

        session["_user_id"] = "2"
        session["_fresh"] = True
        session["session_version"] = 1

    # Attempt an administrative action
    response = client.post(
        "/servers/admin/deactivate/1"
    )

    # Verify that access is forbidden
    assert response.status_code == 403


# Verify that regular servers cannot view activity history
def test_regular_server_activity_history(client):

    with client.session_transaction() as session:

        session["_user_id"] = "2"
        session["_fresh"] = True
        session["session_version"] = 1

    response = client.get(
        "/servers/admin/activity"
    )

    assert response.status_code == 403

    # Verify that administrative requests require a CSRF token
def test_missing_csrf_token(client):

    # Simulate an authenticated administrator
    with client.session_transaction() as session:

        session["_user_id"] = "1"
        session["_fresh"] = True
        session["session_version"] = 1

    # Attempt deactivation without a CSRF token
    response = client.post(
        "/servers/admin/deactivate/2"
    )

    # Verify that Flask rejects the request
    assert response.status_code == 400
    assert b"CSRF" in response.data

    # Verify that the account remains active
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:
        status = connection.execute("""
            SELECT status
            FROM servers
            WHERE id = 2
        """).fetchone()[0]

        assert status == "active"

    finally:
        connection.close()

# Generate a valid CSRF token for authenticated tests
def get_csrf_token(client):

    from flask_wtf.csrf import generate_csrf

    with client.application.test_request_context():

        from flask import session

        token = generate_csrf()
        session_token = session["csrf_token"]

    # Store the matching token in the test client's session
    with client.session_transaction() as session:

        session["csrf_token"] = session_token

    return token

# Verify that administrators cannot deactivate themselves
def test_administrator_self_deactivation(client):

    # Simulate an authenticated administrator
    with client.session_transaction() as session:

        session["_user_id"] = "1"
        session["_fresh"] = True
        session["session_version"] = 1

    # Generate a valid security token
    csrf_token = get_csrf_token(client)

    # Attempt to deactivate the administrator's own account
    response = client.post(
        "/servers/admin/deactivate/1",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    # Verify that the request redirects to Manage Servers
    assert response.status_code == 303
    assert "/servers/admin/manage" in response.headers["Location"]

    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        # Verify that administrator privileges remain unchanged
        administrator = connection.execute("""
            SELECT status, role, session_version
            FROM servers
            WHERE id = 1
        """).fetchone()

        assert administrator == (
            "active",
            "administrator",
            1
        )

        # Verify that no successful modification was recorded
        audit_count = connection.execute("""
            SELECT COUNT(*)
            FROM audit_logs
        """).fetchone()[0]

        assert audit_count == 0

    finally:
        connection.close()

# Verify that a failed audit record reverses account changes
def test_deactivation_rollback(client):

    # Simulate an authenticated administrator
    with client.session_transaction() as session:

        session["_user_id"] = "1"
        session["_fresh"] = True
        session["session_version"] = 1

    # Generate a valid CSRF token
    csrf_token = get_csrf_token(client)

    # Connect to the isolated testing database
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        # Create a trigger that deliberately prevents audit inserts
        connection.execute("""
            CREATE TRIGGER simulate_audit_failure
            BEFORE INSERT ON audit_logs
            BEGIN
                SELECT RAISE(ABORT, 'Simulated audit failure');
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    # Attempt to deactivate the test server
    response = client.post(
        "/servers/admin/deactivate/2",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    # Verify that the application handles the failure
    assert response.status_code == 303

    # Inspect the database after the failed operation
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        # Verify that account changes were reversed
        server = connection.execute("""
            SELECT status, session_version
            FROM servers
            WHERE id = 2
        """).fetchone()

        assert server == ("active", 1)

        # Verify that no successful audit record exists
        audit_count = connection.execute("""
            SELECT COUNT(*)
            FROM audit_logs
        """).fetchone()[0]

        assert audit_count == 0

    finally:
        connection.close()

# Verify that inactive accounts cannot authenticate
def test_inactive_account_authentication(client):

    # Deactivate the fictional test account
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        connection.execute("""
            UPDATE servers
            SET status = 'inactive'
            WHERE id = 2
        """)

        connection.commit()

    finally:
        connection.close()

    # Attempt authentication using the correct password
    server = auth.authenticate_server(
        "test.server",
        "TestServerPassword123!"
    )

    # Authentication must be rejected
    assert server is None

# Verify that inactive accounts cannot access protected pages
def test_inactive_account_session(client):

    # Simulate an existing authenticated session
    with client.session_transaction() as session:

        session["_user_id"] = "2"
        session["_fresh"] = True
        session["session_version"] = 1

    # Verify that the active account can access its dashboard
    response = client.get("/servers/dashboard")

    assert response.status_code == 200

    # Simulate account deactivation
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        connection.execute("""
            UPDATE servers
            SET status = 'inactive',
                session_version = session_version + 1
            WHERE id = 2
        """)

        connection.commit()

    finally:
        connection.close()

    # Attempt to access the dashboard again
    response = client.get(
        "/servers/dashboard",
        follow_redirects=False
    )

    # The existing session must no longer grant access
    assert response.status_code == 302
    assert "/servers/login" in response.headers["Location"]

# Verify that outdated sessions cannot regain access
def test_outdated_session_version(client):

    # Simulate an old authenticated session
    with client.session_transaction() as session:

        session["_user_id"] = "2"
        session["_fresh"] = True
        session["session_version"] = 1

    # Simulate a deactivation and reactivation cycle
    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        connection.execute("""
            UPDATE servers
            SET status = 'active',
                session_version = 3
            WHERE id = 2
        """)

        connection.commit()

    finally:
        connection.close()

    # Attempt access using the outdated session
    response = client.get(
        "/servers/dashboard",
        follow_redirects=False
    )

    assert response.status_code == 302
    assert "/servers/login" in response.headers["Location"]

# Verify the complete account status lifecycle
def test_account_lifecycle(client):

    # Simulate an authenticated administrator
    with client.session_transaction() as session:
        session["_user_id"] = "1"
        session["_fresh"] = True
        session["session_version"] = 1

    # Generate a valid CSRF token
    csrf_token = get_csrf_token(client)

    # Deactivate the test server
    response = client.post(
        "/servers/admin/deactivate/2",
        data={"csrf_token": csrf_token}
    )

    assert response.status_code == 303

    connection = sqlite3.connect(database.DATABASE_PATH)

    try:

        # Verify successful deactivation
        server = connection.execute("""
            SELECT status, session_version
            FROM servers
            WHERE id = 2
        """).fetchone()

        assert server == ("inactive", 2)

        # Verify that authentication is blocked
        assert auth.authenticate_server(
            "test.server",
            "TestServerPassword123!"
        ) is None

        # Reactivate the same account
        response = client.post(
            "/servers/admin/reactivate/2",
            data={"csrf_token": csrf_token}
        )

        assert response.status_code == 303

        # Verify successful reactivation
        server = connection.execute("""
            SELECT status, session_version, role
            FROM servers
            WHERE id = 2
        """).fetchone()

        assert server == ("active", 3, "server")

        # Verify that the original password still works
        assert auth.authenticate_server(
            "test.server",
            "TestServerPassword123!"
        ) is not None

        # Verify that both actions were recorded
        activities = connection.execute("""
            SELECT action
            FROM audit_logs
            WHERE target_id = 2
            ORDER BY id
        """).fetchall()

        assert activities == [
            ("server_deactivated",),
            ("server_reactivated",)
        ]

    finally:
        connection.close()