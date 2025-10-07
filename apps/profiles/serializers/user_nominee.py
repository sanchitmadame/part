from rest_framework import serializers
from apps.profiles.models.user_nominee import UserNominee
from apps.common.crypto.fernet import ManageFernet

class UserNomineeSummarySerializer(serializers.ModelSerializer):
    """
    Serializer for listing nominees with minimal information
    """
    relationship_display = serializers.CharField(source='relationship.label', read_only=True)
    status_display = serializers.CharField(source='status.label', read_only=True)
    
    class Meta:
        model = UserNominee
        fields = [
            'nominee_id', 'full_legal_name', 'relationship', 'relationship_display', 
            'status', 'status_display', 'created_at'
        ]
        read_only_fields = ['nominee_id', 'status', 'created_at']
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Decrypt PII
        mf = ManageFernet()
        if instance.full_legal_name:
            decrypted = mf.decrypt(instance.full_legal_name)
            if decrypted:
                data['full_legal_name'] = decrypted[0]
        return data

class UserNomineeDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed nominee information (view details)
    """
    relationship_display = serializers.CharField(source='relationship.label', read_only=True)
    id_document_type_display = serializers.CharField(source='id_document_type.label', read_only=True)
    status_display = serializers.CharField(source='status.label', read_only=True)
    
    class Meta:
        model = UserNominee
        fields = [
            'nominee_id', 'full_legal_name', 'relationship', 'relationship_display',
            'date_of_birth', 'nationality', 'profile_picture',
            'email_address', 'phone_number',
            'id_document_type', 'id_document_type_display', 'id_number', 'id_expiry_date',
            'status', 'status_display', 'rejection_reason',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'nominee_id', 'status', 'rejection_reason', 
            'created_at', 'updated_at'
        ]
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Decrypt all PII fields
        mf = ManageFernet()
        
        # Decrypt full_legal_name
        if instance.full_legal_name:
            decrypted = mf.decrypt(instance.full_legal_name)
            if decrypted:
                data['full_legal_name'] = decrypted[0]
                
        # Decrypt nationality
        if instance.nationality:
            decrypted = mf.decrypt(instance.nationality)
            if decrypted:
                data['nationality'] = decrypted[0]
                
        # Decrypt email_address
        if instance.email_address:
            decrypted = mf.decrypt(instance.email_address)
            if decrypted:
                data['email_address'] = decrypted[0]
                
        # Decrypt phone_number
        if instance.phone_number:
            decrypted = mf.decrypt(instance.phone_number)
            if decrypted:
                data['phone_number'] = decrypted[0]
                
        # Decrypt id_number
        if instance.id_number:
            decrypted = mf.decrypt(instance.id_number)
            if decrypted:
                data['id_number'] = decrypted[0]
                # Mask ID number
                if data['id_number'] and len(data['id_number']) > 4:
                    data['id_number'] = '*' * (len(data['id_number']) - 4) + data['id_number'][-4:]
                    
        return data

class UserNomineeCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating or updating a nominee
    """
    class Meta:
        model = UserNominee
        fields = [
            'full_legal_name', 'relationship', 'date_of_birth', 'nationality', 
            'profile_picture', 'email_address', 'phone_number',
            'id_document_type', 'id_number', 'id_expiry_date'
        ]
    
    def validate(self, data):
        # Add any specific validation rules
        return data
        
    def create(self, validated_data):
        # Encrypt sensitive fields before saving
        mf = ManageFernet()
        
        if 'full_legal_name' in validated_data:
            validated_data['full_legal_name'] = mf.encrypt(validated_data['full_legal_name'])
            
        if 'nationality' in validated_data:
            validated_data['nationality'] = mf.encrypt(validated_data['nationality'])
            
        if 'email_address' in validated_data:
            validated_data['email_address'] = mf.encrypt(validated_data['email_address'])
            
        if 'phone_number' in validated_data:
            validated_data['phone_number'] = mf.encrypt(validated_data['phone_number'])
            
        if 'id_number' in validated_data:
            validated_data['id_number'] = mf.encrypt(validated_data['id_number'])
        
        # User reference is set in the view's perform_create
        return super().create(validated_data)
        
    def update(self, instance, validated_data):
        # Encrypt sensitive fields before saving
        mf = ManageFernet()
        
        if 'full_legal_name' in validated_data:
            validated_data['full_legal_name'] = mf.encrypt(validated_data['full_legal_name'])
            
        if 'nationality' in validated_data:
            validated_data['nationality'] = mf.encrypt(validated_data['nationality'])
            
        if 'email_address' in validated_data:
            validated_data['email_address'] = mf.encrypt(validated_data['email_address'])
            
        if 'phone_number' in validated_data:
            validated_data['phone_number'] = mf.encrypt(validated_data['phone_number'])
            
        if 'id_number' in validated_data:
            validated_data['id_number'] = mf.encrypt(validated_data['id_number'])
            
        # Only allow updates if status is PENDING or REJECTED
        if instance.status.code not in ['PENDING', 'REJECTED']:
            raise serializers.ValidationError("Cannot update nominee once approved")
            
        return super().update(instance, validated_data)

# Admin serializer
class AdminNomineeStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for admin to update nominee status
    """
    class Meta:
        model = UserNominee
        fields = ['status', 'rejection_reason']
        
    def validate(self, data):
        # If status is REJECTED, rejection_reason must be provided
        if data.get('status') and data['status'].code == 'REJECTED' and not data.get('rejection_reason'):
            raise serializers.ValidationError({"rejection_reason": "Rejection reason is required when rejecting a nominee"})
        return data 