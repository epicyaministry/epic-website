# Import Flask modules
from flask import Flask, render_template, request
from flask import Flask, render_template, request, redirect, url_for

# Import database modules
import sqlite3
from database import DATABASE_PATH

# Create the EPIC application
app = Flask(__name__)

# Homepage
@app.route("/")
@app.route("/index.html")
def home():
    return render_template("index.html")

# EPIC merchandise page
@app.route("/shop")
def shop():
    return render_template("shop.html")

# Membership registration page
@app.route("/join.html")
def join():
    return render_template("join.html")

# Receive membership registration information
# Receive and save membership registrations
@app.route("/register", methods=["POST"])
def register():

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