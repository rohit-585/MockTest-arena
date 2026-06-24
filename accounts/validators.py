# accounts/validators.py
# Custom password strength validator for MockTest Arena signup.
# Enforces: at least 1 uppercase, 1 lowercase, 1 number, 1 special character.

import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class StrongPasswordValidator:
    """
    Validates that a password meets MockTest Arena's strength requirements:
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 number
    - At least 1 special character (!@#$%^&*()_+-=[]{}|;:,.<>?)
    """

    def validate(self, password, user=None):
        errors = []

        if not re.search(r'[A-Z]', password):
            errors.append(_("Password must contain at least 1 uppercase letter."))

        if not re.search(r'[a-z]', password):
            errors.append(_("Password must contain at least 1 lowercase letter."))

        if not re.search(r'[0-9]', password):
            errors.append(_("Password must contain at least 1 number."))

        if not re.search(r'[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', password):
            errors.append(_("Password must contain at least 1 special character (!@#$%^&* etc.)."))

        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return _(
            "Your password must contain at least 1 uppercase letter, "
            "1 lowercase letter, 1 number, and 1 special character."
        )