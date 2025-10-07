from rest_framework.views import APIView
from rest_framework.response import Response
from apps.master import util
from rest_framework.permissions import IsAuthenticated
from apps.master.models import Occasion, RelationShip
from apps.master.serializers import OccasionSerializer, RelationShipSerializer
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination


class OccasionView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request, pk=None):
        try:
            serializer = OccasionSerializer(data=request.data)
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
            occasion_id = request.query_params.get("occasion_id")
            occasion_obj = Occasion.objects.get(id=occasion_id)
            serializer = OccasionSerializer(data=request.data, instance=occasion_obj, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Occasion updated successfully."))
            else: 
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Occasion.DoesNotExist:
            return Response(util.error(self, 'Occasion not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "An error occurred while updating the occasion.", str(e)), status=400)
    
    def patch(self, request):
        return self.put(request)
        
    def delete(self, request):
        try:
            occasion_id = request.query_params.get("occasion_id")
            obj_occation = Occasion.objects.get(id=occasion_id)
            obj_occation.delete()
            return Response(util.success(self, "Occasion Deleted Successfully."))
        except Occasion.DoesNotExist:
            return Response(util.error(self, "The Requested Occasion Does Not Exist."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
        
    #Pagination and search
    def get(self, request):
        try:
            occasion_id = request.query_params.get("occasion_id")
            
            if occasion_id is not None: 
                try:
                    obj_occasion = Occasion.objects.get(id=occasion_id)
                    serializers_occasion = OccasionSerializer(obj_occasion).data
                    return Response(util.success(self, serializers_occasion))
                except Occasion.DoesNotExist:
                    return Response(util.error(self, "Occasion Does Not Exist."))
                
            else:
                items_per_page = 10
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page

                obj_occasion = Occasion.objects.all().order_by('-id')
                paginated_queryset = paginator.paginate_queryset(obj_occasion, request)
                serializers_occasion = OccasionSerializer(paginated_queryset, many=True).data
                all_data = {
                    'occasion': serializers_occasion,
                    'occasion_count': len(serializers_occasion),  
                }

                return Response(util.success(self, all_data))
        except Exception as e:
            return Response(util.error(self, "Something Went wrong!", str(e)))

        

class RelationShipView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)
    
    #Pagination and search
    def get(self, request, pk=None):
        try:
            relationship_id = request.query_params.get("relationship_id")
            
            if relationship_id is not None: 
                try:
                    obj_relationship = RelationShip.objects.get(id = relationship_id)
                    serializers_relationship = RelationShipSerializer(obj_relationship).data
                except RelationShip.DoesNotExist:
                    return Response(util.error(self,"Occation Does Not Exits."))
                return Response(util.success(self, serializers_relationship ))
            else :
                items_per_page = 10
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                obj_relationship = RelationShip.objects.all().order_by('-id')
                paginated_queryset = paginator.paginate_queryset(obj_relationship, request)
                serializers_relationship = RelationShipSerializer(paginated_queryset,many=True).data
                all_data = {
                    'relationship': serializers_relationship,
                    'relationship_count': len(serializers_relationship),
                }
                return Response(util.success(self, all_data))
                
        except Exception as e :
            return Response(util.error(self,"Something Went wrong!", str(e)))
        
    def post(self, request, pk=None):
        try:
            serializer = RelationShipSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Relationship created successfully.")) 
            else: 
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
        
    def put(self, request, pk=None):
        try:
            relationship_id = request.query_params.get("relationship_id")
            relationship_obj = RelationShip.objects.get(id=relationship_id)
            serializer = RelationShipSerializer(data=request.data, instance=relationship_obj, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Relationship updated successfully."))
            else: 
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except RelationShip.DoesNotExist:
            return Response(util.error(self, 'Relationship not found.'))
        except Exception as e:
            return Response(util.error(self, "An error occurred while updating the relationship.", str(e)))
    
    def patch(self, request):
        return self.put(request)
        
    def delete(self, request, pk=None):
        try:
            relationship_id = request.query_params.get("relationship_id")
            obj_relationship = RelationShip.objects.get(id=relationship_id)
            obj_relationship.delete()
            return Response(util.success(self, "RelationShip Deleted Successfully."))
        except RelationShip.DoesNotExist:
            return Response(util.error(self, "The Requested RelationShip Does Not Exist."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
    
    
        
    

    
    
        
    
        
    
        

        
    







