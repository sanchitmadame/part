# accounts/validators.py

from django.core.exceptions import ValidationError
import re
from django.utils.translation import gettext as _

class SpecialCharacterValidator:
    def validate(self, password, user=None):
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError(
                _("This password must contain at least one special character: !@#$%^&*(),.?\":{}|<>"),
                code='password_no_special',
            )

    def get_help_text(self):
        return _(
            "Your password must contain at least one special character: !@#$%^&*(),.?\":{}|<>"
        )
