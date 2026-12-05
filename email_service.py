# Import email and security libraries
import os
import ssl
import smtplib

from html import escape
from urllib.parse import quote
from email.message import EmailMessage
from email.utils import formataddr


# Send an email using the configured SMTP server
def send_email(recipient, subject, body, html_body=None):

    # Retrieve email configuration
    mail_server = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    mail_port = int(os.getenv("MAIL_PORT", "587"))
    mail_username = os.getenv("MAIL_USERNAME")
    mail_password = os.getenv("MAIL_PASSWORD")

    sender_name = os.getenv(
        "MAIL_SENDER_NAME",
        "EPIC Young Adults Ministry"
    )

    # Verify that email credentials are configured
    if not mail_username or not mail_password:
        raise RuntimeError("Email credentials are not configured.")

    # Prevent emails from being sent during online demonstrations
    if os.getenv("RENDER") == "true":
        raise RuntimeError("Online email delivery is not enabled.")

    # Create the email message
    message = EmailMessage()

    message["From"] = formataddr(
        (sender_name, mail_username)
    )

    message["To"] = recipient
    message["Subject"] = subject

    # Add the plain-text version
    message.set_content(body)

    # Add the designed HTML version, if provided
    if html_body:
        message.add_alternative(
            html_body,
            subtype="html"
        )

    # Create a secure connection
    context = ssl.create_default_context()

    # Connect to Gmail and send the message
    with smtplib.SMTP(
        mail_server,
        mail_port,
        timeout=20
    ) as server:

        server.ehlo()
        server.starttls(context=context)
        server.ehlo()

        server.login(mail_username, mail_password)

        server.send_message(message)

    return True

# Send a branded account activation invitation
def send_activation_email(recipient, first_name, username, token):

    # Retrieve the configured website address
    base_url = os.getenv(
        "APP_BASE_URL",
        "http://127.0.0.1:5000"
    ).rstrip("/")

    # Build the secure activation link
    activation_url = (
        f"{base_url}/servers/activate/{quote(token, safe='')}"
    )

    # Email subject
    subject = "You're Invited to Serve | EPIC Servers Portal"

    # Plain-text email version
    body = f"""
Dear {first_name},

You have been invited to join the EPIC Servers Portal.

Your username: {username}

Activate your account using the following link:

{activation_url}

This invitation expires in 48 hours.

Through love serve one another.
Galatians 5:13

EPIC Young Adults Ministry
Everything's Possible In Christ
"""

    # Escape dynamic values for safe HTML rendering
    safe_name = escape(first_name)
    safe_username = escape(username)
    safe_url = escape(activation_url, quote=True)

    # Branded HTML email version
    html_body = f"""
    <html>
    <body style="margin:0; padding:20px;
                 background:#F2EDE4;
                 font-family:Arial,sans-serif;
                 color:#1C1C1C;">

        <div style="max-width:560px;
                    margin:auto;
                    background:#FFFFFF;
                    border-radius:10px;
                    overflow:hidden;">

            <!-- EPIC branding -->
            <div style="background:#1C1C1C;
                        padding:30px;
                        text-align:center;">

                <h1 style="color:#D4B477;
                           font-size:38px;
                           margin:0;">
                    EPIC
                </h1>

                <p style="color:#FFFFFF;
                          font-size:11px;
                          letter-spacing:2px;">
                    EVERYTHING'S POSSIBLE IN CHRIST
                </p>

            </div>

            <!-- Email content -->
            <div style="padding:35px;">

                <p style="color:#A87519;
                          text-align:center;
                          font-size:12px;
                          letter-spacing:2px;">
                    CALLED TO SERVE
                </p>

                <h2 style="font-family:Georgia,serif;
                           text-align:center;">
                    Welcome to the Team!
                </h2>

                <p>Dear {safe_name},</p>

                <p style="line-height:1.7;">
                    You have been invited to join the EPIC
                    Servers Portal, a dedicated space for
                    our serving team to collaborate, grow,
                    and carry out our ministry's mission.
                </p>

                <!-- Assigned username -->
                <div style="background:#FAF7F0;
                            padding:20px;
                            text-align:center;
                            border:1px solid #E5DCCB;
                            border-radius:6px;">

                    <p style="color:#666666;
                              font-size:12px;
                              margin:0 0 8px;">
                        YOUR ASSIGNED USERNAME
                    </p>

                    <strong style="font-size:18px;">
                        {safe_username}
                    </strong>

                </div>

                <p style="line-height:1.7;">
                    To get started, activate your account
                    and create your personal password.
                </p>

                <!-- Activation button -->
                <div style="text-align:center;
                            margin:30px 0;">

                    <a href="{safe_url}"
                       style="background:#A87519;
                              color:#FFFFFF;
                              padding:15px 30px;
                              text-decoration:none;
                              border-radius:5px;
                              display:inline-block;
                              font-weight:bold;">

                        Activate My Account

                    </a>

                </div>

                <p style="font-size:12px;
                          color:#666666;
                          text-align:center;">
                    This invitation expires in 48 hours
                    and can only be used once.
                </p>

                <hr style="border:0;
                           border-top:1px solid #E5DCCB;
                           margin:25px 0;">

                <!-- Scripture -->
                <p style="font-family:Georgia,serif;
                          font-style:italic;
                          color:#A87519;
                          text-align:center;">
                    "Through love serve one another."
                </p>

                <p style="font-size:12px;
                          color:#666666;
                          text-align:center;">
                    Galatians 5:13
                </p>

            </div>

            <!-- Footer -->
            <div style="background:#FAF7F0;
                        padding:20px;
                        text-align:center;
                        font-size:12px;
                        color:#666666;">

                <strong>EPIC Young Adults Ministry</strong>

                <p>Passaic, New Jersey</p>

                <p>For the greater glory of God.</p>

            </div>

        </div>

    </body>
    </html>
    """

    # Deliver the invitation
    return send_email(
        recipient,
        subject,
        body,
        html_body
    )

# Send a secure password recovery email
def send_password_reset_email(recipient, first_name, token):

    # Retrieve the website address
    base_url = os.getenv(
        "APP_BASE_URL",
        "http://127.0.0.1:5000"
    ).rstrip("/")

    # Build the password recovery link
    reset_url = (
        f"{base_url}/servers/reset-password/{quote(token, safe='')}"
    )

    subject = "Reset Your Password | EPIC Servers Portal"

    # Plain-text email
    body = f"""
Dear {first_name},

We received a request to reset your EPIC Servers Portal password.

Reset your password using the following link:

{reset_url}

This link expires in 30 minutes.

If you did not request a password reset, you may safely
ignore this email.

EPIC Young Adults Ministry
Everything's Possible In Christ
"""

    # Escape dynamic HTML content
    safe_name = escape(first_name)
    safe_url = escape(reset_url, quote=True)

    # Branded HTML email
    html_body = f"""
    <html>
    <body style="margin:0; padding:20px;
                 background:#F2EDE4;
                 font-family:Arial,sans-serif;
                 color:#1C1C1C;">

        <div style="max-width:560px;
                    margin:auto;
                    background:#FFFFFF;
                    border-radius:10px;
                    overflow:hidden;">

            <div style="background:#1C1C1C;
                        padding:30px;
                        text-align:center;">

                <h1 style="color:#D4B477;
                           font-size:38px;
                           margin:0;">
                    EPIC
                </h1>

                <p style="color:#FFFFFF;
                          font-size:11px;
                          letter-spacing:2px;">
                    EVERYTHING'S POSSIBLE IN CHRIST
                </p>

            </div>

            <div style="padding:35px;">

                <p style="color:#A87519;
                          text-align:center;
                          font-size:12px;
                          letter-spacing:2px;">
                    ACCOUNT RECOVERY
                </p>

                <h2 style="font-family:Georgia,serif;
                           text-align:center;">
                    Reset Your Password
                </h2>

                <p>Dear {safe_name},</p>

                <p style="line-height:1.7;">
                    We received a request to reset your
                    EPIC Servers Portal password.
                    Click the button below to create
                    a new password.
                </p>

                <div style="text-align:center;
                            margin:30px 0;">

                    <a href="{safe_url}"
                       style="background:#A87519;
                              color:#FFFFFF;
                              padding:15px 30px;
                              text-decoration:none;
                              border-radius:5px;
                              display:inline-block;
                              font-weight:bold;">

                        Reset My Password

                    </a>

                </div>

                <p style="font-size:12px;
                          color:#666666;
                          text-align:center;">
                    This secure link expires in 30 minutes
                    and can only be used once.
                </p>

                <hr style="border:0;
                           border-top:1px solid #E5DCCB;
                           margin:25px 0;">

                <p style="font-size:13px;
                          color:#666666;
                          line-height:1.6;">
                    If you did not request a password reset,
                    you may safely ignore this email.
                    Your current password will remain unchanged.
                </p>

            </div>

            <div style="background:#FAF7F0;
                        padding:20px;
                        text-align:center;
                        font-size:12px;
                        color:#666666;">

                <strong>EPIC Young Adults Ministry</strong>

                <p>Passaic, New Jersey</p>

                <p>For the greater glory of God.</p>

            </div>

        </div>

    </body>
    </html>
    """

    return send_email(
        recipient,
        subject,
        body,
        html_body
    )