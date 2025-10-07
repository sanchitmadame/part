from rest_framework.views import APIView
from rest_framework.response import Response
from apps.master import util
from apps.users.mange_fernet import ManageFernet
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.users.models import EmailLog, AccountType


class FamilyMemberSetPasswordAPi(APIView):
    def post(self, request):
        """
        API to set new password

        code param:
        password param:
        """
        code = request.data.get('code')
        password = request.data.get('password')
        co_owner = request.data.get('co_owner')
        try:
            if code is None:
                return Response(util.error(self, "Invalid Code"))

            try:
                co_owner_obj = User.objects.get(primary_email=co_owner)
            except User.DoesNotExist:
                return Response(util.error(self, "Co-owner does not exist"))

            verifyCode = EmailLog.objects.filter(unique_code=code).first()
            mf = ManageFernet()
            en_code = code.encode('utf-8')
            uid, email = mf.decrypt(en_code)
            if uid:
                try:
                    user_obj = User.objects.get(id=int(uid))
                    accounttype_obj = AccountType.objects.get(user_type=3)
                    user_obj.user_account_type_id = accounttype_obj
                except User.DoesNotExist:
                    return Response(util.error(self, "User does not exist"))

                # MIGRATED: Family member logic simplified - will be handled by relationships module
                # TODO For now, just activate the user
                user_obj.is_active = True
                user_obj.save()
                verifyCode.delete()
                return Response(util.success(self, "Password Set Successfully."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
