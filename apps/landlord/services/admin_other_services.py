from apps.landlord.utils.hostfully_helpers import AdminLandlordHelper

class AdminLandlordServices:

    @classmethod
    def get_owners(cls, page=1, page_size=10):
        return AdminLandlordHelper.get_owners(page=page, page_size=page_size)

    @classmethod
    def get_all_owners(cls):
        return AdminLandlordHelper.get_all_owners()
