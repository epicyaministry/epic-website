# Import Flask modules
from flask import (
    Flask, render_template, request,
    redirect, url_for, Response, session, flash
)

# Import Python standard library modules
import os
import hmac
import sqlite3
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# Import portal authentication
from flask_login import (
    login_user, logout_user,
    login_required, current_user
)

# Import security protections
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Import EPIC authentication module
from auth import login_manager, authenticate_server

# Import administrator permissions
from permissions import admin_required

# Import automatic username generation
from migrate_usernames import generate_username

# Import database modules
from database import DATABASE_PATH, DEMO_MODE
from demo_setup import initialize_demo

# Import secure account token functions
from tokens import (
    generate_token,
    validate_token,
    activate_account,
    reset_password
)

# Import branded account emails
from email_service import (
    send_activation_email,
    send_password_reset_email
)

# Create the EPIC application
app = Flask(__name__)

# Initialize the separate demonstration database on Render
if DEMO_MODE:
    initialize_demo()

# Online preview configuration
PREVIEW_MODE = (
    os.getenv("PREVIEW_MODE", "").lower() == "true"
    or os.getenv("RENDER") == "true"
)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

# Configure portal session security
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("RENDER") == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8)
)

# Connect Flask-Login to the application
login_manager.init_app(app)

# Initialize CSRF protection
# Apply protection explicitly to portal forms for now
app.config["WTF_CSRF_CHECK_DEFAULT"] = False
csrf = CSRFProtect(app)

# Limit repeated login attempts
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    storage_uri="memory://",
    default_limits=[]
)

# Protect the online development preview
# Protect the online website preview
@app.before_request
def protect_preview():

    if not PREVIEW_MODE:
        return None

    # Retrieve preview credentials
    username = os.getenv("PREVIEW_USERNAME", "")
    password = os.getenv("PREVIEW_PASSWORD", "")

    # Prevent access if credentials are missing
    if not username or not password:
        return Response(
            "Preview configuration unavailable.",
            status=503
        )

    # Verify website preview authentication
    auth = request.authorization

    if (
        not auth
        or not hmac.compare_digest(
            (auth.username or "").encode("utf-8"),
            username.encode("utf-8")
        )
        or not hmac.compare_digest(
            (auth.password or "").encode("utf-8"),
            password.encode("utf-8")
        )
    ):
        return Response(
            "Authentication required.",
            status=401,
            headers={
                "WWW-Authenticate": 'Basic realm="EPIC Preview"'
            }
        )

    # Block the portal unless demonstration mode is enabled
    if (
        request.path == "/servers"
        or request.path.startswith("/servers/")
    ) and not DEMO_MODE:
        return Response(
            "Portal unavailable during preview.",
            status=403
        )

    return None

# Verify that authenticated sessions are still valid
@app.before_request
def verify_session_version():

    # Only check authenticated accounts
    if current_user.is_authenticated:

        # Retrieve the version stored during login
        stored_version = session.get("session_version")

        # Retrieve the current database version
        current_version = current_user.session_version

        # Reject outdated sessions
        if stored_version != current_version:

            logout_user()
            session.clear()

            flash(
                "Your session has expired. Please sign in again.",
                "warning"
            )

            return redirect(url_for("server_login"))

# Homepage
@app.route("/")
@app.route("/index.html")
def home():
    return render_template("index.html")

# EPIC Servers Portal login
@app.route("/servers/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
@limiter.limit("20 per hour", methods=["POST"])
def server_login():

    # Keep portal authentication local during development
    if PREVIEW_MODE and not DEMO_MODE:
        return Response(
            "Portal unavailable during preview.",
            status=403
        )

    # Redirect authenticated servers to their dashboard
    if current_user.is_authenticated:
        return redirect(url_for("server_dashboard"))

    # Process submitted login credentials
    if request.method == "POST":

        # Verify CSRF token
        csrf.protect()

        # Retrieve submitted credentials
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # Authenticate the server
        server = authenticate_server(username, password)

                # Create authenticated session
        if server:

            session.clear()

            login_user(server, remember=False)

            # Store the current account session version
            session["session_version"] = server.session_version

            # Apply the configured session lifetime
            session.permanent = True

            return redirect(
                url_for("server_dashboard"),
                code=303
            )

        # Display a generic authentication error
        return render_template(
            "server-login.html",
            error="Invalid username or password."
        ), 401
    
    # Display the login page
    return render_template("server-login.html")

# Reset a server's password
@app.route("/servers/reset-password/<token>", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def server_reset_password(token):

    # Disable password resets during online demonstrations
    if PREVIEW_MODE or DEMO_MODE:
        return Response(
            "Password reset is unavailable during preview.",
            status=403
        )

    # Validate the recovery token
    account = validate_token(token, "password_reset")

    error = None
    success = False

    # Process the password reset form
    if request.method == "POST":

        csrf.protect()

        if account:

            password = request.form.get("password", "")

            confirm_password = request.form.get(
                "confirm_password", ""
            )

            # Validate password length
            if not 12 <= len(password) <= 128:

                error = (
                    "Your password must contain "
                    "between 12 and 128 characters."
                )

            # Confirm that both passwords match
            elif password != confirm_password:

                error = "Your passwords do not match."

            # Securely replace the password
            elif reset_password(token, password):

                logout_user()
                session.clear()

                success = True
                account = None

            else:

                account = None

    # Render the password reset page
    response = app.make_response(
        render_template(
            "reset-password.html",
            account=account,
            error=error,
            success=success
        )
    )

    # Prevent caching and referrer leakage
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response

# Request a password recovery email
@app.route("/servers/forgot-password", methods=["GET", "POST"])
@limiter.limit("3 per minute", methods=["POST"])
@limiter.limit("10 per hour", methods=["POST"])
def forgot_password():

    # Disable recovery during online demonstrations
    if PREVIEW_MODE or DEMO_MODE:
        return Response(
            "Password recovery is unavailable during preview.",
            status=403
        )

    submitted = False

    if request.method == "POST":

        csrf.protect()

        # Retrieve and normalize the email address
        email = request.form.get("email", "").strip().lower()

        server = None

        if email and len(email) <= 254:

            connection = sqlite3.connect(DATABASE_PATH)
            connection.row_factory = sqlite3.Row

            try:

                # Only active accounts can reset passwords
                server = connection.execute("""
                    SELECT id, first_name, email
                    FROM servers
                    WHERE email = ?
                    AND status = 'active'
                """, (email,)).fetchone()

            finally:

                connection.close()

        if server:

            try:

                # Generate a secure recovery token
                token = generate_token(
                    server["id"],
                    "password_reset"
                )

                # Deliver the recovery email
                send_password_reset_email(
                    server["email"],
                    server["first_name"],
                    token
                )

            except Exception as error:

                print(
                    "Password recovery error:",
                    type(error).__name__,
                    flush=True
                )

        # Display the same message regardless of account existence
        submitted = True

    response = app.make_response(
        render_template(
            "forgot-password.html",
            submitted=submitted
        )
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response

# Activate an invited EPIC server account
@app.route("/servers/activate/<token>", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def server_activate(token):

    # Disable account activation during online preview
    if PREVIEW_MODE:
        return Response(
            "Account activation is unavailable during preview.",
            status=403
        )

    # Validate the invitation
    account = validate_token(token, "activation")

    error = None
    success = False

    # Process the password creation form
    if request.method == "POST":

        csrf.protect()

        if account:

            password = request.form.get("password", "")

            confirm_password = request.form.get(
                "confirm_password", ""
            )

            # Validate password length
            if not 12 <= len(password) <= 128:

                error = (
                    "Your password must contain "
                    "between 12 and 128 characters."
                )

            # Verify that both passwords match
            elif password != confirm_password:

                error = "Your passwords do not match."

            # Activate the account
            elif activate_account(token, password):

                session.clear()
                success = True
                account = None

            else:

                account = None

    # Prevent caching or leaking the invitation URL
    response = app.make_response(
        render_template(
            "activate-account.html",
            account=account,
            error=error,
            success=success
        )
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response

# Protected EPIC Servers dashboard
@app.route("/servers/dashboard")
@login_required
def server_dashboard():

    # Prevent online portal access during development
    if PREVIEW_MODE and not DEMO_MODE:
        return Response(
            "Portal unavailable during preview.",
            status=403
        )

    # Connect to the EPIC database
    connection = sqlite3.connect(DATABASE_PATH)

    # Allow database columns to be accessed by name
    connection.row_factory = sqlite3.Row

    try:

        # Count all active server accounts
        active_servers = connection.execute("""
            SELECT COUNT(*)
            FROM servers
            WHERE status = 'active'
        """).fetchone()[0]

        # Count all registered committees
        total_committees = connection.execute("""
            SELECT COUNT(*)
            FROM committees
        """).fetchone()[0]

        # Retrieve committees assigned to the signed-in server
        my_committees = connection.execute("""
            SELECT
                committees.name,
                committees.description,
                server_committees.position
            FROM server_committees
            JOIN committees
                ON committees.id = server_committees.committee_id
            WHERE server_committees.server_id = ?
            ORDER BY committees.name
        """, (current_user.id,)).fetchall()

        # Retrieve committee overview for administrators only
        all_committees = []

        if current_user.role == "administrator":

            all_committees = connection.execute("""
                SELECT
                    committees.id,
                    committees.name,
                    committees.description,
                    COUNT(servers.id) AS server_count
                FROM committees
                LEFT JOIN server_committees
                    ON committees.id = server_committees.committee_id
                LEFT JOIN servers
                    ON server_committees.server_id = servers.id
                    AND servers.status = 'active'
                GROUP BY committees.id
                ORDER BY committees.id
            """).fetchall()

    finally:

        # Close the database connection
        connection.close()

    # Send database information to the dashboard
    return render_template(
        "server-dashboard.html",
        active_servers=active_servers,
        total_committees=total_committees,
        my_committees=my_committees,
        all_committees=all_committees
    )

# Administrator server management
@app.route("/servers/admin/manage")
@admin_required
def manage_servers():

    # Prevent access during online preview
    if PREVIEW_MODE and not DEMO_MODE:
        return Response(
            "Portal unavailable during preview.",
            status=403
        )

    # Connect to the EPIC database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Retrieve registered server accounts
        servers = connection.execute("""
            SELECT
                id,
                first_name,
                last_name,
                username,
                email,
                role,
                status,
                created_at
            FROM servers
            ORDER BY first_name, last_name
        """).fetchall()

        # Calculate account statistics
        total_servers = len(servers)

        active_servers = sum(
            1 for server in servers
            if server["status"] == "active"
        )

        invited_servers = sum(
            1 for server in servers
            if server["status"] == "invited"
        )

        inactive_servers = sum(
            1 for server in servers
            if server["status"] == "inactive"
        )

    finally:

        connection.close()

    # Display server management page
    return render_template(
        "manage-servers.html",
        servers=servers,
        total_servers=total_servers,
        active_servers=active_servers,
        invited_servers=invited_servers,
        inactive_servers=inactive_servers
    )

# Create new EPIC server accounts
@app.route("/servers/admin/add", methods=["GET", "POST"])
@admin_required
def add_server():

    # Prevent account creation in the online demonstration
    if DEMO_MODE:
        return Response(
            "Account creation is disabled in demonstration mode.",
            status=403
        )
    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    # Enforce database relationships
    connection.execute("PRAGMA foreign_keys = ON")

    try:

        # Retrieve available committees
        committees = connection.execute("""
            SELECT id, name
            FROM committees
            ORDER BY id
        """).fetchall()

        # Process submitted account information
        if request.method == "POST":

            # Verify CSRF protection
            csrf.protect()

            # Retrieve personal information
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            role = request.form.get("role", "server")

            # Retrieve selected committee IDs
            selected_committees = request.form.getlist("committees")

            # Initialize validation error
            error = None

            # Validate personal information
            if not all([first_name, last_name, email]):
                error = "Please complete all required fields."

            elif len(first_name) > 60 or len(last_name) > 60:
                error = "First and last names must not exceed 60 characters."

            elif email.count("@") != 1 or any(c.isspace() for c in email):
                error = "Please enter a valid email address."

            elif not all(email.split("@")) or len(email) > 254:
                error = "Please enter a valid email address."

            # Validate account role
            elif role not in [
                "administrator",
                "coordinator",
                "subcoordinator",
                "server"
            ]:
                error = "Please select a valid account role."

            # Validate committee selections
            valid_committee_ids = {
                str(committee["id"]) for committee in committees
            }

            if not set(selected_committees).issubset(valid_committee_ids):
                error = "Invalid committee selection."

            # Generate the base username
            base_username = generate_username(first_name, last_name)

            if not any(c.isalnum() for c in base_username):
                error = "Unable to generate a valid username."

            # Display validation errors
            if error:
                return render_template(
                    "add-server.html",
                    committees=committees,
                    error=error
                ), 400

            # Begin a protected database transaction
            connection.execute("BEGIN IMMEDIATE")

            # Check for duplicate email addresses
            existing_email = connection.execute("""
                SELECT id
                FROM servers
                WHERE email = ?
            """, (email,)).fetchone()

            if existing_email:

                connection.rollback()

                return render_template(
                    "add-server.html",
                    committees=committees,
                    error="An account with this email already exists."
                ), 409

            # Ensure the username is unique
            username = base_username
            suffix = 2

            while connection.execute("""
                SELECT id
                FROM servers
                WHERE username = ?
            """, (username,)).fetchone():

                username = f"{base_username}{suffix}"
                suffix += 1

            # Create the invited server account
            cursor = connection.execute("""
                INSERT INTO servers (
                    first_name,
                    last_name,
                    username,
                    email,
                    role,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'invited')
            """, (
                first_name,
                last_name,
                username,
                email,
                role
            ))

            # Retrieve the new server's database ID
            server_id = cursor.lastrowid

            # Save committee assignments
            for committee_id in set(selected_committees):

                connection.execute("""
                    INSERT INTO server_committees (
                        server_id,
                        committee_id,
                        position
                    )
                    VALUES (?, ?, 'server')
                """, (
                    server_id,
                    int(committee_id)
                ))

                        # Save the new server and committee assignments
            connection.commit()

            # Generate and deliver the account invitation
            try:

                invitation_token = generate_token(
                    server_id,
                    "activation"
                )

                send_activation_email(
                    email,
                    first_name,
                    username,
                    invitation_token
                )

                flash(
                    f"Account created successfully. "
                    f"Invitation sent to {email}.",
                    "success"
                )
            except Exception as error:

                # Display the error type for local debugging
                print("Invitation error:", type(error).__name__)

                # Preserve the account if email delivery fails

                flash(
                    "Account created successfully, but the "
                    "invitation email could not be sent. "
                    "Please request a new invitation.",
                    "warning"
                )

            return redirect(
                url_for("manage_servers"),
                code=303
            )

        # Display the account creation form
        return render_template(
            "add-server.html",
            committees=committees
        )

    except sqlite3.IntegrityError:

        # Undo incomplete database changes
        connection.rollback()

        return render_template(
            "add-server.html",
            committees=committees,
            error="Unable to create the account."
        ), 409

    finally:

        # Close the database connection
        connection.close()

# Convert UTC timestamps to New Jersey local time
def format_activity_timestamp(timestamp):

    # Interpret the stored timestamp as UTC
    utc_time = datetime.strptime(
        timestamp,
        "%Y-%m-%d %H:%M:%S"
    ).replace(tzinfo=timezone.utc)

    # Convert to Eastern Time
    local_time = utc_time.astimezone(
        ZoneInfo("America/New_York")
    )

    # Return a readable date and time
    return local_time.strftime(
        "%B %d, %Y at %I:%M %p %Z"
    )

# Format administrative activity values for display
def format_activity_value(key, value, committee_names):

    # Convert committee IDs into readable committee names
    if key == "committees":

        if not value:
            return "No committee assignments"

        assignments = []

        for committee_id, position in value.items():

            name = committee_names.get(
                str(committee_id),
                f"Committee #{committee_id}"
            )

            assignments.append(
                f"{name} — {position.title()}"
            )

        return "\n".join(sorted(assignments))

    # Format account roles and statuses
    if key in ("role", "status"):
        return value.title()

    # Preserve other account information
    return value

# Deactivate an existing server account
@app.route("/servers/admin/deactivate/<int:server_id>", methods=["POST"])
@admin_required
def deactivate_server(server_id):

    # Prevent modifications in demonstration mode
    if DEMO_MODE:
        return Response(
            "Account modifications are disabled in demonstration mode.",
            status=403
        )

    # Validate the security token
    csrf.protect()

    # Prevent administrators from deactivating themselves
    if int(current_user.id) == server_id:
        flash("You cannot deactivate your own account.", "warning")
        return redirect(url_for("manage_servers"), code=303)

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Start a secure database transaction
        connection.execute("BEGIN IMMEDIATE")

        # Recheck the acting administrator's permissions
        administrator = connection.execute("""
            SELECT role, status, session_version
            FROM servers
            WHERE id = ?
        """, (current_user.id,)).fetchone()

        if (
            not administrator
            or administrator["role"] != "administrator"
            or administrator["status"] != "active"
            or administrator["session_version"] != session.get("session_version")
        ):
            connection.rollback()
            return Response("Administrator access required.", status=403)

        # Retrieve the account being deactivated
        server = connection.execute("""
            SELECT id, username, role, status
            FROM servers
            WHERE id = ?
        """, (server_id,)).fetchone()

        # Verify that the account exists
        if not server:
            connection.rollback()
            flash("Server account not found.", "warning")
            return redirect(url_for("manage_servers"), code=303)

        # Only active accounts can be deactivated
        if server["status"] != "active":
            connection.rollback()
            flash("Only active accounts can be deactivated.", "warning")
            return redirect(url_for("manage_servers"), code=303)

        # Protect the last active administrator
        if server["role"] == "administrator":

            active_admins = connection.execute("""
                SELECT COUNT(*)
                FROM servers
                WHERE role = 'administrator'
                AND status = 'active'
            """).fetchone()[0]

            if active_admins <= 1:
                connection.rollback()
                flash(
                    "The last active administrator cannot be deactivated.",
                    "warning"
                )
                return redirect(url_for("manage_servers"), code=303)

        # Deactivate the account and invalidate existing sessions
        connection.execute("""
            UPDATE servers
            SET status = 'inactive',
                session_version = session_version + 1
            WHERE id = ?
        """, (server_id,))

        # Invalidate outstanding account security tokens
        connection.execute("""
            UPDATE account_tokens
            SET used_at = CURRENT_TIMESTAMP
            WHERE server_id = ?
            AND used_at IS NULL
        """, (server_id,))

        # Prepare the administrative audit record
        audit_details = json.dumps({
            "before": {"status": "active"},
            "after": {"status": "inactive"}
        })

        # Record the deactivation in Activity History
        connection.execute("""
            INSERT INTO audit_logs (
                actor_id,
                actor_username,
                target_id,
                target_username,
                action,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            current_user.id,
            current_user.username,
            server_id,
            server["username"],
            "server_deactivated",
            audit_details
        ))

        # Save all changes together
        connection.commit()

        flash("Server account deactivated successfully.", "success")

    except sqlite3.Error as error:

        # Reverse all changes if an operation fails
        connection.rollback()

        app.logger.error(
            "Server deactivation failed: %s",
            type(error).__name__
        )

        flash("Unable to deactivate the account.", "warning")

    finally:

        # Close the database connection
        connection.close()

    return redirect(url_for("manage_servers"), code=303)

# Reactivate an existing server account
@app.route("/servers/admin/reactivate/<int:server_id>", methods=["POST"])
@admin_required
def reactivate_server(server_id):

    # Prevent modifications in demonstration mode
    if DEMO_MODE:
        return Response(
            "Account modifications are disabled in demonstration mode.",
            status=403
        )

    # Validate the security token
    csrf.protect()

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Start a database transaction
        connection.execute("BEGIN IMMEDIATE")

        # Recheck the acting administrator's permissions
        administrator = connection.execute("""
            SELECT role, status, session_version
            FROM servers
            WHERE id = ?
        """, (current_user.id,)).fetchone()

        if (
            not administrator
            or administrator["role"] != "administrator"
            or administrator["status"] != "active"
            or administrator["session_version"] != session.get("session_version")
        ):
            connection.rollback()
            return Response("Administrator access required.", status=403)

        # Retrieve the account being reactivated
        server = connection.execute("""
            SELECT id, username, status, password_hash
            FROM servers
            WHERE id = ?
        """, (server_id,)).fetchone()

        # Verify that the account exists
        if not server:
            connection.rollback()
            flash("Server account not found.", "warning")
            return redirect(url_for("manage_servers"), code=303)

        # Only inactive accounts can be reactivated
        if server["status"] != "inactive":
            connection.rollback()
            flash(
                "Only inactive accounts can be reactivated.",
                "warning"
            )
            return redirect(url_for("manage_servers"), code=303)

        # Verify that the account was previously activated
        if not server["password_hash"]:
            connection.rollback()
            flash(
                "This account must complete account activation.",
                "warning"
            )
            return redirect(url_for("manage_servers"), code=303)

        # Restore account access and invalidate old sessions
        connection.execute("""
            UPDATE servers
            SET status = 'active',
                session_version = session_version + 1
            WHERE id = ?
        """, (server_id,))

        # Invalidate any outstanding security tokens
        connection.execute("""
            UPDATE account_tokens
            SET used_at = CURRENT_TIMESTAMP
            WHERE server_id = ?
            AND used_at IS NULL
        """, (server_id,))

        # Prepare the administrative audit record
        audit_details = json.dumps({
            "before": {"status": "inactive"},
            "after": {"status": "active"}
        })

        # Record the reactivation in Activity History
        connection.execute("""
            INSERT INTO audit_logs (
                actor_id,
                actor_username,
                target_id,
                target_username,
                action,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            current_user.id,
            current_user.username,
            server_id,
            server["username"],
            "server_reactivated",
            audit_details
        ))

        # Save all changes together
        connection.commit()

        flash("Server account reactivated successfully.", "success")

    except sqlite3.Error as error:

        # Reverse all changes if an operation fails
        connection.rollback()

        app.logger.error(
            "Server reactivation failed: %s",
            type(error).__name__
        )

        flash("Unable to reactivate the account.", "warning")

    finally:

        # Close the database connection
        connection.close()

    return redirect(url_for("manage_servers"), code=303)

# Administrative activity history
@app.route("/servers/admin/activity")
@admin_required
def activity_history():

    # Connect to the EPIC database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Count all administrative activities
        total_activities = connection.execute("""
            SELECT COUNT(*)
            FROM audit_logs
        """).fetchone()[0]

        # Count account modifications
        account_updates = connection.execute("""
            SELECT COUNT(*)
            FROM audit_logs
            WHERE action = 'server_updated'
        """).fetchone()[0]

        # Retrieve the most recent administrative activities
        records = connection.execute("""
            SELECT
                id,
                actor_id,
                actor_username,
                target_id,
                target_username,
                action,
                details,
                created_at
            FROM audit_logs
            ORDER BY created_at DESC, id DESC
            LIMIT 100
        """).fetchall()

                # Retrieve committee names for readable activity records
        committee_records = connection.execute("""
            SELECT id, name
            FROM committees
        """).fetchall()

        # Map committee IDs to their corresponding names
        committee_names = {
            str(committee["id"]): committee["name"]
            for committee in committee_records
        }

        # Convert stored JSON into Python dictionaries
        activities = []

        for record in records:

            # Convert the database record into a dictionary
            activity = dict(record)

            # Format the timestamp for local display
            activity["formatted_timestamp"] = (
                format_activity_timestamp(record["created_at"])
            )

            # Decode the stored audit information
            details = json.loads(record["details"])

            before = details.get("before", {})
            after = details.get("after", {})

            # Store only information that was modified
            changed_before = {}
            changed_after = {}

            # Compare the previous and updated values
            for key in dict.fromkeys([*before, *after]):

                if before.get(key) != after.get(key):

                    changed_before[key] = format_activity_value(
                        key,
                        before.get(key, ""),
                        committee_names
                    )

                    changed_after[key] = format_activity_value(
                        key,
                        after.get(key, ""),
                        committee_names
                    )

            # Prepare the formatted comparison
            activity["details"] = {
                "before": changed_before,
                "after": changed_after
            }

            activities.append(activity)

    finally:

        # Close the database connection
        connection.close()

    # Display the administrative activity history
    return render_template(
        "activity-history.html",
        activities=activities,
        total_activities=total_activities,
        account_updates=account_updates
    )

# ==========================================
# COMMITTEE MANAGEMENT
# ==========================================

@app.route("/servers/admin/committees")
@admin_required
def manage_committees():

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Retrieve committees and count active team members
        committees = connection.execute("""
            SELECT
                c.id,
                c.name,
                c.description,

                COUNT(DISTINCT CASE
                    WHEN s.status = 'active'
                    THEN s.id
                END) AS total_members,

                COUNT(DISTINCT CASE
                    WHEN sc.position = 'director'
                    AND s.status = 'active'
                    THEN s.id
                END) AS total_directors,

                COUNT(DISTINCT CASE
                    WHEN sc.position = 'server'
                    AND s.status = 'active'
                    THEN s.id
                END) AS total_servers

            FROM committees c

            LEFT JOIN server_committees sc
                ON c.id = sc.committee_id

            LEFT JOIN servers s
                ON sc.server_id = s.id

            GROUP BY c.id, c.name, c.description

            ORDER BY c.id

        """).fetchall()

    finally:
        connection.close()

    # Display the committee management page
    return render_template(
        "manage-committees.html",
        committees=committees
    )


# ==========================================
# INDIVIDUAL COMMITTEE DETAILS
# ==========================================

@app.route("/servers/admin/committees/<int:committee_id>")
@admin_required
def committee_detail(committee_id):

    # Connect to the EPIC database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        # Retrieve the selected committee
        committee = connection.execute("""
            SELECT id, name, description
            FROM committees
            WHERE id = ?
        """, (committee_id,)).fetchone()

        # Handle committees that do not exist
        if not committee:
            return Response(
                "Committee not found.",
                status=404
            )

        # Retrieve all assigned committee members
        members = connection.execute("""
            SELECT
                s.id,
                s.first_name,
                s.last_name,
                s.username,
                s.role,
                s.status,
                sc.position,
                sc.assigned_at

            FROM server_committees sc

            JOIN servers s
                ON sc.server_id = s.id

            WHERE sc.committee_id = ?

            ORDER BY s.first_name, s.last_name

        """, (committee_id,)).fetchall()

        # Separate directors from regular servers
        directors = [
            member for member in members
            if member["position"] == "director"
        ]

        servers = [
            member for member in members
            if member["position"] == "server"
        ]

        # Calculate active committee statistics
        active_directors = sum(
            1 for member in directors
            if member["status"] == "active"
        )

        active_servers = sum(
            1 for member in servers
            if member["status"] == "active"
        )

        active_members = active_directors + active_servers

    finally:

        # Close the database connection
        connection.close()

    # Display the individual committee workspace
    return render_template(
        "committee-detail.html",
        committee=committee,
        directors=directors,
        servers=servers,
        active_directors=active_directors,
        active_servers=active_servers,
        active_members=active_members
    )


# Retrieve and update an existing server account
@app.route("/servers/admin/edit/<int:server_id>", methods=["GET", "POST"])
@admin_required
def edit_server(server_id):

    # Prevent account modifications during demonstrations
    if request.method == "POST" and DEMO_MODE:
        return Response(
            "Account modifications are disabled in demonstration mode.",
            status=403
        )

    # Verify CSRF protection for submitted changes
    if request.method == "POST":
        csrf.protect()

    # Connect to the database
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    # Enforce database relationships
    connection.execute("PRAGMA foreign_keys = ON")

    try:

        # Prevent simultaneous conflicting account updates
        if request.method == "POST":
            connection.execute("BEGIN IMMEDIATE")

        # Retrieve the server's account information
        server = connection.execute("""
            SELECT
                id,
                first_name,
                last_name,
                username,
                email,
                role,
                status,
                created_at
            FROM servers
            WHERE id = ?
        """, (server_id,)).fetchone()

        # Handle accounts that do not exist
        if not server:

            flash("Server account not found.", "warning")

            return redirect(url_for("manage_servers"))

        # Retrieve all available committees
        committees = connection.execute("""
            SELECT id, name, description
            FROM committees
            ORDER BY id
        """).fetchall()

        # Retrieve the server's current committee assignments
        assignments = connection.execute("""
            SELECT committee_id, position
            FROM server_committees
            WHERE server_id = ?
        """, (server_id,)).fetchall()

                # Organize assignments by committee ID
        assigned_committees = {
            assignment["committee_id"]: assignment["position"]
            for assignment in assignments
        }

        # Process submitted account changes
        if request.method == "POST":

            # Retrieve submitted personal information
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            role = request.form.get("role", "")

            # Preserve the existing email until verification is implemented
            email = server["email"]

            # Retrieve selected committees
            selected_committees = request.form.getlist("committees")

            # Initialize validation error
            error = None

            # Validate personal information
            if not first_name or not last_name:
                error = "Please complete all required fields."

            elif len(first_name) > 60 or len(last_name) > 60:
                error = "Names must not exceed 60 characters."

            # Validate account role
            elif role not in [
                "administrator",
                "coordinator",
                "subcoordinator",
                "server"
            ]:
                error = "Invalid account role."

            # Validate committee IDs
            valid_committee_ids = {
                str(committee["id"])
                for committee in committees
            }

            if not set(selected_committees).issubset(valid_committee_ids):
                error = "Invalid committee selection."

            # Validate committee positions
            new_assignments = {}

            if not error:

                for committee_id in set(selected_committees):

                    position = request.form.get(
                        f"position_{committee_id}", ""
                    )

                    if position not in ["director", "server"]:
                        error = "Invalid committee position."
                        break

                    new_assignments[int(committee_id)] = position

                        # Protect the last active administrator
            if (
                not error
                and server["role"] == "administrator"
                and server["status"] == "active"
                and role != "administrator"
            ):

                active_admins = connection.execute("""
                    SELECT COUNT(*)
                    FROM servers
                    WHERE role = 'administrator'
                    AND status = 'active'
                """).fetchone()[0]

                if active_admins <= 1:

                    error = (
                        "The last active administrator "
                        "cannot be assigned a different role."
                    )

                        # Prevent administrators from changing their own role
            if (
                not error
                and int(current_user.id) == server_id
                and role != server["role"]
            ):
                error = "You cannot change your own account role."

            # Stop processing if any validation fails
            if error:

                # Cancel the database transaction
                connection.rollback()

                return render_template(
                    "edit-server.html",
                    server=server,
                    committees=committees,
                    assigned_committees=assigned_committees,
                    error=error
                ), 400
            
            # Recheck the acting administrator's permissions
            administrator = connection.execute("""
                SELECT role, status, session_version
                FROM servers
                WHERE id = ?
            """, (current_user.id,)).fetchone()

            if (
                not administrator
                or administrator["role"] != "administrator"
                or administrator["status"] != "active"
                or administrator["session_version"]
                != session.get("session_version")
            ):
                connection.rollback()

                return Response(
                    "Administrator access required.",
                    status=403
                )

            # Determine whether account permissions changed
            permissions_changed = (
                role != server["role"]
                or new_assignments != assigned_committees
            )

            # Update personal information and account role
            connection.execute("""
                UPDATE servers
                SET first_name = ?,
                    last_name = ?,
                    role = ?,
                    session_version = session_version + ?
                WHERE id = ?
            """, (
                first_name,
                last_name,
                role,
                int(permissions_changed),
                server_id
            ))

            # Remove committee memberships that were unchecked
            for committee_id in assigned_committees:

                if committee_id not in new_assignments:

                    connection.execute("""
                        DELETE FROM server_committees
                        WHERE server_id = ?
                        AND committee_id = ?
                    """, (server_id, committee_id))

            # Add or update committee assignments
            for committee_id, position in new_assignments.items():

                connection.execute("""
                    INSERT INTO server_committees (
                        server_id,
                        committee_id,
                        position
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(server_id, committee_id)
                    DO UPDATE SET position = excluded.position
                """, (
                    server_id,
                    committee_id,
                    position
                ))

                        # Capture the account information before the update
            previous_details = {
                "first_name": server["first_name"],
                "last_name": server["last_name"],
                "role": server["role"],
                "committees": assigned_committees
            }

            # Capture the updated account information
            updated_details = {
                "first_name": first_name,
                "last_name": last_name,
                "role": role,
                "committees": new_assignments
            }

            # Record the administrative action only if changes occurred
            if previous_details != updated_details:

                audit_details = json.dumps({
                    "before": previous_details,
                    "after": updated_details
                })

                connection.execute("""
                    INSERT INTO audit_logs (
                        actor_id,
                        actor_username,
                        target_id,
                        target_username,
                        action,
                        details
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    current_user.id,
                    current_user.username,
                    server_id,
                    server["username"],
                    "server_updated",
                    audit_details
                ))

                
            # Save all changes together
            connection.commit()

            # Confirm the successful update
            flash(
                "Server account updated successfully.",
                "success"
            )

            return redirect(
                url_for("manage_servers"),
                code=303
            )
        
        
        # Display the Edit Server page
        return render_template(
            "edit-server.html",
            server=server,
            committees=committees,
            assigned_committees=assigned_committees
        )

    except sqlite3.Error as error:

        # Undo incomplete database changes
        connection.rollback()

        # Record the error type without exposing sensitive information
        app.logger.error(
            "Server account update failed: %s",
            type(error).__name__
        )

        # Notify the administrator
        flash(
            "Unable to process the server account. Please try again.",
            "warning"
        )

        return redirect(
            url_for("manage_servers"),
            code=303
        )

    finally:

        # Close the database connection
        connection.close()

# Resend an invitation to an existing server
@app.route("/servers/admin/resend/<int:server_id>", methods=["POST"])
@admin_required
@limiter.limit("5 per minute")
def resend_invitation(server_id):

    # Prevent email delivery during online demonstrations
    if PREVIEW_MODE or DEMO_MODE:
        return Response(
            "Invitation delivery is unavailable during preview.",
            status=403
        )

    # Protect the form submission
    csrf.protect()

    # Retrieve the existing server account
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:

        server = connection.execute("""
            SELECT id, first_name, username, email, status
            FROM servers
            WHERE id = ?
        """, (server_id,)).fetchone()

    finally:

        connection.close()

    # Verify that the account is eligible
    if not server or server["status"] != "invited":

        flash(
            "Only invited accounts can receive a new invitation.",
            "warning"
        )

        return redirect(url_for("manage_servers"), code=303)

    try:

        # Generate a new secure invitation
        token = generate_token(server_id, "activation")

        # Send the branded invitation email
        send_activation_email(
            server["email"],
            server["first_name"],
            server["username"],
            token
        )

        flash(
            f"Invitation successfully sent to {server['email']}.",
            "success"
        )

    except Exception as error:

        # Display the error type without exposing credentials
        print(
            "Resend invitation error:",
            type(error).__name__,
            flush=True
        )

        flash(
            "The invitation could not be sent. Please try again.",
            "warning"
        )

    return redirect(url_for("manage_servers"), code=303)

# Secure server logout
@app.route("/servers/logout", methods=["POST"])
@login_required
def server_logout():

    # Verify CSRF token
    csrf.protect()

    # End the authenticated session
    logout_user()

    session.clear()

    return redirect(
        url_for("server_login"),
        code=303
    )

# EPIC merchandise page
@app.route("/shop")
def shop():
    return render_template("shop.html")

# Individual merchandise product page
@app.route("/shop/product/<product_id>")
def product_detail(product_id):
    return render_template(
        "product.html",
        product_id=product_id
    )

# EPIC shopping cart page
@app.route("/shop/cart")
def cart():
    return render_template("cart.html")

# Membership registration page
@app.route("/join.html")
def join():
    return render_template("join.html")

# Receive membership registration information
# Receive and save membership registrations
@app.route("/register", methods=["POST"])
def register():
    # Disable membership submissions during online preview
    if PREVIEW_MODE:
        return registration_error(
            "Membership registration is disabled during "
            "the website preview.",
            403
        )
    # Retrieve submitted form information
    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    age = request.form.get("age", type=int)
    city = request.form.get("city", "").strip()
    language = request.form.get("language", "")
    parish = request.form.get("parish", "").strip()
    referral = request.form.get("referral", "")
    expectations = request.form.get("expectations", "").strip()
    consent = 1 if request.form.get("consent") == "on" else 0

    # Validate required fields
    if not all([first_name, last_name, email, phone, age, language]):
        return registration_error(
            "Please complete all required fields."
        )

    # Validate age
    if not 18 <= age <= 35:
        return registration_error(
            "EPIC membership is open to young adults ages 18–35."
        )

    # Basic email validation
    if "@" not in email:
        return registration_error(
            "Please enter a valid email address."
        )

    # Validate preferred language
    if language not in ["english", "spanish", "both"]:
        return registration_error(
            "Please select a valid preferred language."
        )

    # Verify consent
    if consent != 1:
        return registration_error(
            "Please provide your consent before registering."
        )

    # Connect to the EPIC database
    connection = sqlite3.connect(DATABASE_PATH)

    try:

        # Insert the new member
        connection.execute("""
            INSERT INTO members (
                first_name,
                last_name,
                email,
                phone,
                age,
                city,
                language,
                parish,
                referral,
                expectations,
                consent
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            first_name,
            last_name,
            email,
            phone,
            age,
            city,
            language,
            parish,
            referral,
            expectations,
            consent
        ))

        # Permanently save the registration
        connection.commit()

    except sqlite3.IntegrityError:

        return registration_error(
            "We couldn't complete your registration. "
            "Please contact our ministry for assistance.",
            409
        )

    finally:

        # Close the database connection
        connection.close()

    # Confirm successful registration
    # Redirect after successful registration
    return redirect(url_for("registration_success"), code=303)

# Registration confirmation page
@app.route("/registration-success")
def registration_success():
    return render_template("registration-success.html")
# Display registration errors
def registration_error(message, status_code=400):

    return render_template(
        "registration-error.html",
        error_message=message
    ), status_code

# Start the local development server
if __name__ == "__main__":
    app.run(debug=True)