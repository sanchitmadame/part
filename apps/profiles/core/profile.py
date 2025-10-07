from apps.accounts.models.active_profile import ActiveProfile
from apps.reference.models.account_role import AccountRole


class ProfileCore:

    @staticmethod
    def get_all_active_profiles(user_id):
        """
        Returns all active profiles for a given user.
        """
        # all_profiles = Profile.objects.filter(
        #     activeprofile__user=user_id,
        #     activeprofile__is_active=True
        # ).select_related('persona').order_by('-activeprofile__created_at')
        # return all_profiles
        raise NotImplementedError("ProfileCore is legacy and not supported in canonical profiles module.")
        return ActiveProfile.objects.filter(
            user_id=user_id,
            is_active=True
        ).prefetch_related('profile', 'persona').order_by('-created_at')