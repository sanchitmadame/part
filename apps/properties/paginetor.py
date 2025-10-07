from rest_framework.pagination import PageNumberPagination

class MyPagination(PageNumberPagination):
    page_size = 10
    page_query_param = 'page'

class MyMorePagination(PageNumberPagination):
    page_size = 20
    page_query_param = 'page'