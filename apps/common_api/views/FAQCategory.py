from rest_framework.views import APIView
from rest_framework.views import Response

from apps.master import util
from apps.master.models import FAQCategory, FAQAnswer
from apps.master.serializers import FAQCategorySerializer, FAQAnswerSerializer


# faq get api to user show
class FAQCategoryGetAPI(APIView):
    def get(self, request):
        try:
            active_categories = FAQCategory.objects.filter(is_active=True).order_by('id')
            serializer = FAQCategorySerializer(active_categories, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


# get api behalf of category_id
class FAQAnswerGetAPI(APIView):

    def get(self, request):
        try:
            active_answers = FAQAnswer.objects.filter(is_active=True)
            serializer = FAQAnswerSerializer(active_answers, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class FAQCategoryFAQAnsAPI(APIView):
    def get(self, request):
        try:
            active_categories = FAQCategory.objects.filter(is_active=True).order_by('id')
            serializer = FAQCategorySerializer(active_categories, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)