import logging

from rest_framework import serializers
from apps.accounts.models import User
from .models import RelationshipApp, RelationshipRole

logger = logging.getLogger(__name__)


class RelationshipAppSerializer(serializers.ModelSerializer):
    class Meta:
        model = RelationshipApp
        fields = [
            "relationship_id",
            "name",
            "email_address",
            "personal_message",
            "relationship",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["relationship_id", "created_at", "updated_at"]

    def create(self, validated_data):
        return super().create(validated_data)

    def run_validation(self, data=serializers.empty):
        try:
            return super().run_validation(data)
        except Exception as e:
            logger.error(f"Error validating relationship app data: {str(e)}")
            raise


class RelationshipRoleSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        # Always set name from the related RelationshipApp
        relationship = validated_data.get('relationship')
        if relationship:
            validated_data['name'] = relationship.name
        return super().create(validated_data)
    relationship_id = serializers.UUIDField(required=False,
        error_messages={
            'required': 'Please provide the relationship_id',
            'invalid': 'Invalid relationship_id format'
        }
    )
    user_id = serializers.UUIDField(
        required=True,
        error_messages={
            'required': 'Please provide the user ID',
            'invalid': 'Invalid user ID format'
        }
    )
    role = serializers.ChoiceField(
        choices=RelationshipRole.ROLE_CHOICES,
        required=True,
        error_messages={
            'required': 'Please select a role',
            'invalid_choice': 'Invalid role selected. Please choose a valid role.'
        }
    
    )

    class Meta:
        model = RelationshipRole
        fields = [
            "id",
            "relationship_id",
            "user_id",
            "name",
            "role",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        # Handle relationship_id only for creation (when instance is None)
        relationship_id = attrs.pop('relationship_id', None)
        
        if self.instance is None:  # Creating new instance
            if not relationship_id:
                raise serializers.ValidationError({'relationship_id': 'relationship_id is required for creating new roles'})
            try:
                attrs['relationship'] = RelationshipApp.objects.get(relationship_id=relationship_id)
            except RelationshipApp.DoesNotExist:
                raise serializers.ValidationError({'relationship_id': 'Invalid relationship_id'})
        
        # Validate user_id if provided
        user_id = attrs.get('user_id')
        if user_id and not User.objects.filter(user_id=user_id).exists():
            raise serializers.ValidationError({'user_id': 'Invalid user ID'})

        # Check for duplicate role assignment only for new instances or when changing key fields
        if self.instance is None:  # Creating new instance
            relationship = attrs.get('relationship')
            if RelationshipRole.objects.filter(
                relationship=relationship,
                user_id=user_id,
                role=attrs.get('role')
            ).exists():
                raise serializers.ValidationError({'role': 'This role is already assigned to this user for this relationship'})
        else:  # Updating existing instance
            # Only check for duplicates if we're changing the role or user_id
            current_instance = self.instance
            new_role = attrs.get('role', current_instance.role)
            new_user_id = attrs.get('user_id', current_instance.user_id)
            
            # Check if another role assignment exists (excluding current instance)
            if (new_role != current_instance.role or new_user_id != current_instance.user_id):
                if RelationshipRole.objects.filter(
                    relationship=current_instance.relationship,
                    user_id=new_user_id,
                    role=new_role
                ).exclude(id=current_instance.id).exists():
                    raise serializers.ValidationError({'role': 'This role is already assigned to this user for this relationship'})

        return attrs



    def to_representation(self, instance):
        """
        Override to include relationship_id in the response
        """
        representation = super().to_representation(instance)
        if instance.relationship:
            representation['relationship_id'] = instance.relationship.relationship_id
        return representation
    