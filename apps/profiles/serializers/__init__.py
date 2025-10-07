from .user_address import UserAddressSerializer
from .occasion import UserSpecialOccasionSerializer
from .persona import PersonaSerializer
from .user_role_profile import ProfileSerializer  # If ProfileSerializer is still the correct class name, otherwise update to AccountRoleSerializer if renamed.
from .user_nominee import (
    UserNomineeSummarySerializer,
    UserNomineeDetailSerializer,
    UserNomineeCreateUpdateSerializer,
    AdminNomineeStatusUpdateSerializer,
)

from .family_member import (
    UserFamilyMemberSerializer,
    FamilyMemberInviteSerializer,
    FamilyMemberAcceptSerializer,
    FamilyMemberUpdateSerializer,
    FamilyMemberSummarySerializer,
    RelationshipTypeSerializer,
    FamilyMemberPermissionSerializer,
)

from .kyc_document import (
    KycDocumentUploadSerializer,
    KycDocumentReadSerializer,
    KycDocumentListSerializer,
    KycDocumentStatusSerializer,
    KycVerificationStatusSerializer,
    KycDocumentUploadResponseSerializer,
    KycDocumentDeleteSerializer,
)
