from rest_framework import status
from rest_framework.views import APIView
from rest_framework.views import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import FAQCategory, FAQAnswer
from apps.master.serializers import FAQCategorySerializer, FAQAnswerSerializer


class FAQCategoryView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request, id=None):
        try:
            if id is not None:
                faq_category = FAQCategory.objects.get(id=id)
                serializer = FAQCategorySerializer(faq_category)
                return Response(util.success(self, serializer.data))
            else:
                faq_categories = FAQCategory.objects.all().order_by('id')
                serializer = FAQCategorySerializer(faq_categories, many=True)
                return Response(util.success(self, serializer.data))
        except FAQCategory.DoesNotExist as e:
            return Response(util.error(self, 'FAQCategory does not found.'), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            serializer = FAQCategorySerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Category created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, id=None):
        try:
            faq_category = FAQCategory.objects.get(id=id)
            serializer = FAQCategorySerializer(data=request.data, instance=faq_category, partial=True)
            if request.data.get('is_show_on_top', False):
                top_faq_count = FAQCategory.objects.filter(is_show_on_top=True).count()
                if top_faq_count >= 4 and not faq_category.is_show_on_top:
                    return Response(util.error(self, "You can only select 4 active FAQCategory for top display."),
                                    status=status.HTTP_400_BAD_REQUEST)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Category updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)

        except FAQCategory.DoesNotExist as e:
                return Response(util.error(self, 'FAQCategory does not found.'), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def patch(self, request, id=None):
        return self.put(request, id)

    def delete(self, request, id=None):
        try:
            faq_category = FAQCategory.objects.get(id=id)
            if faq_category.faqanswer_set.exists():
                return Response(util.error(self, "FAQ Category allocated to FAQ answer"), status=status.HTTP_400_BAD_REQUEST)
            else:
                faq_category.delete()
                return Response(util.success(self, 'Category deleted successfully'))
        except FAQCategory.DoesNotExist as e:
            return Response(util.error(self, 'FAQCategory does not found.'), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


# geting data for edit
class FAQCategoryGet(APIView):
    def get(self, request):
        try:
            category_id = request.query_params.get('category_id')
            if not category_id:
                return Response(util.error(self, "Required query-param: category_id"))
            faq_category = FAQCategory.objects.get(id=category_id)
            faq_category_data = FAQCategorySerializer(faq_category).data
            return Response(util.success(self, faq_category_data))
        except FAQCategory.DoesNotExist as e:
            return Response(util.error(self, "FAQCategory not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class FAQCategoryStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            faqcategory_id = request.query_params.get('faqcategory_id')
            if not faqcategory_id:
                return Response(util.error(self, 'Required query-param: faqcategory_id'))
            obj_faqans = FAQCategory.objects.get(id=faqcategory_id)
            obj_faqans.is_active = not obj_faqans.is_active
            obj_faqans.save()
            return Response(util.success(self, 'Status Changed'))
        except FAQCategory.DoesNotExist as e:
            return Response(util.error(self, "FAQCategory not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class FAQAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            category_id = request.GET.get('category_id')
            if not category_id:
                return Response(util.error(self, "Required query-param: category_id"))

            faq_answers = FAQAnswer.objects.filter(category_id_id=category_id).order_by('position')
            faq_answers_data = FAQAnswerSerializer(faq_answers, many=True).data
            return Response(util.success(self, faq_answers_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            FAQAnswerSerializer.is_valid_position(request.data.get('position'), request.data.get('category_id'))
            serializer = FAQAnswerSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Answer added successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, id=None):
        try:
            faqans_id = request.query_params.get('faqans_id')
            if not faqans_id:
                raise Exception('Required query-param: faqans_id')

            faq_answer = FAQAnswer.objects.get(id=faqans_id)

            FAQAnswerSerializer.is_valid_position(request.data.get('position'), faq_answer.category_id, faqans_id)

            serializer = FAQAnswerSerializer(data=request.data, instance=faq_answer, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'FAQ Answer updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)
        except FAQAnswer.DoesNotExist as e:
            return Response(util.error(self, 'FAQAnswer does not found.'), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, id=None):
        return self.put(request, id)

    def delete(self, request, id=None):
        try:
            faq_answer = FAQAnswer.objects.get(id=id)
            faq_answer.delete()
            return Response(util.success(self, 'Answer deleted successfully'))
        except FAQAnswer.DoesNotExist:
            return Response(util.error(self, 'FAQAnswer not found'), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class FAQAnswerGet(APIView):
    def get(self, request):
        try:
            faqans_id = request.query_params.get('faqans_id')
            if not faqans_id:
                return Response(util.error(self, "Required query-param: faqans_id"), status=status.HTTP_400_BAD_REQUEST)

            faq_answer = FAQAnswer.objects.get(id=faqans_id)
            serializer = FAQAnswerSerializer(faq_answer)
            return Response(util.success(self, serializer.data))
        except FAQAnswer.DoesNotExist as e:
            return Response(util.error(self, "FAQAnswer not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class FAQAnswerStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            faqanswer_id = request.GET.get('faqanswer_id')
            if not faqanswer_id:
                return Response(util.error(self, "Required query-param: faqanswer_id"), status=status.HTTP_400_BAD_REQUEST)
            obj_faqans = FAQAnswer.objects.get(id=faqanswer_id)
            obj_faqans.is_active = not obj_faqans.is_active
            obj_faqans.save()
            return Response(util.success(self, 'Status Changed'))
        except FAQAnswer.DoesNotExist as e:
            return Response(util.error(self, "FAQAnswer not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


# display status active
class FAQAnswerTagStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            faqanswer_id = request.GET.get('faqanswer_id')
            if not faqanswer_id:
                return Response(util.error(self, "Required query-param: faqanswer_id"), status=status.HTTP_400_BAD_REQUEST)

            obj_faqans = FAQAnswer.objects.get(id=faqanswer_id)
            obj_faqans.is_display = not obj_faqans.is_display
            obj_faqans.save()
            return Response(util.success(self, 'Status Changed'))
        except FAQAnswer.DoesNotExist as e:
            return Response(util.error(self, "FAQAnswer not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


# For home page
class DisplayFAQAnswer(APIView):
    def get(self, request):
        try:
            faq = FAQAnswer.objects.filter(is_active=True, is_display=True).order_by('position')
            serializer = FAQAnswerSerializer(faq, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)
