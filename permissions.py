# Import tools for permission enforcement
from functools import wraps
from flask import abort
from flask_login import current_user, login_required


# Restrict administrative pages to administrators
def admin_required(function):

    @wraps(function)
    @login_required
    def decorated_function(*args, **kwargs):

        # Verify administrator permissions
        if current_user.role != "administrator":
            abort(403)

        # Allow authorized access
        return function(*args, **kwargs)

    return decorated_function