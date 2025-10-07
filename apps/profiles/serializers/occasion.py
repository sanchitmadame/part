from rest_framework import serializers
from apps.profiles.models.user_special_occasion import UserSpecialOccasion
from apps.reference.models import OccasionType, OccasionRelation


class UserSpecialOccasionSerializer(serializers.ModelSerializer):
    """
    Serializer for UserSpecialOccasion. Uses OccasionType and OccasionRelation as SlugRelatedFields (code).
    """

    occasion_type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=OccasionType.objects.all(),
        help_text="Type of occasion (e.g., BIRTHDAY, ANNIVERSARY, etc.)",
    )
    relation = serializers.SlugRelatedField(
        slug_field="code",
        queryset=OccasionRelation.objects.all(),
        help_text="Relation to the user (e.g., SELF, SPOUSE, etc.)",
    )

    class Meta:
        model = UserSpecialOccasion
        fields = [
            "occasion_id",
            "user",
            "occasion_type",
            "relation",
            "related_person_name",
            "occasion_date",
            "notes",
            "deleted_at",
        ]
        read_only_fields = ["occasion_id", "user", "deleted_at"]
