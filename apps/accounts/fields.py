from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers


class CaseInsensitiveSlugRelatedField(serializers.SlugRelatedField):
    """
    Like SlugRelatedField but does case-insensitive lookups
    on the slug_field.
    """

    default_error_messages = {
        "does_not_exist": "Object with {slug_field}={value} does not exist."
    }

    def to_internal_value(self, data):
        lookup_kwargs = {f"{self.slug_field}__iexact": data}
        try:
            return self.get_queryset().get(**lookup_kwargs)
        except ObjectDoesNotExist:
            self.fail("does_not_exist", slug_field=self.slug_field, value=data)
