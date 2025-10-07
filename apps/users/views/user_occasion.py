from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.master import util
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.users.models import UserOccasion
from apps.users.serializers import UserOccasionSerializer
from rest_framework.exceptions import ValidationError

class UserOccasionView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = UserOccasionSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Occasion created successfully.")) 
            else: 
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
        
    def put(self, request):
        try:
            useroccasion_id = request.query_params.get("useroccation_id")
            useroccasion_obj = UserOccasion.objects.get(id=useroccasion_id)
            serializer = UserOccasionSerializer(data=request.data, instance=useroccasion_obj, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "User Occasion updated successfully."))
            else: 
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except UserOccasion.DoesNotExist:
            return Response(util.error(self, 'User Occasion not found.'), status=400)
        except Exception as e:
            return Response(util.error(self, "An error occurred while updating the user occasion.", str(e)), status=400)

    def patch(self, request):
        return self.put(request)
       
    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            useroccation_id = request.query_params.get("useroccation_id")
            if user_id :
                try :
                    user_obj = User.objects.get(id = user_id)
                except User.DoesNotExist :
                    return Response(util.error(self, "User Does Not Exist."), status=400)
                
                obj_occation = UserOccasion.objects.filter(user_auth = user_obj).order_by('-id')
                serializers_useroccation = UserOccasionSerializer(obj_occation,many=True).data
            elif useroccation_id :
                try:
                    obj_occation = UserOccasion.objects.get(id = useroccation_id)
                    serializers_useroccation = UserOccasionSerializer(obj_occation).data
                except UserOccasion.DoesNotExist:
                    return Response(util.error(self,"Occation Does Not Exits."), status=400)
            return Response(util.success(self, serializers_useroccation))
        except Exception as e :
            return Response(util.error(self,"Something Went wrong!", str(e)), status=400)
        
    def delete(self, request):
        try:
            occasion_id = request.query_params.get("useroccation_id")
            try:
                obj_occation = UserOccasion.objects.get(id=occasion_id)
                obj_occation.delete()
                return Response(util.success(self, "User Occasion Deleted Successfully."))
            except UserOccasion.DoesNotExist:
                return Response(util.error(self, "The Requested Occasion Does Not Exist."), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
        
    
        
    


