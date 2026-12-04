# Import Flask modules
from multiprocessing import connection

from flask import (
    Flask, render_template, request,
    redirect, url_for, Response, session
)
import os
import hmac

# Import portal authentication
from flask_login import (
    login_user, logout_user,
    login_required, current_user
)

# Import security protections
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import timedelta

# Import EPIC authentication module
from auth import login_manager, authenticate_server

# Import administrator permissions
from permissions import admin_required

# Import automatic username generation
from migrate_usernames import generate_username

# Import database modules
import sqlite3
from database import DATABASE_PATH, DEMO_MODE
from demo_setup import initialize_demo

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

            # Permanently save the new account
            connection.commit()

            # Return to server management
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