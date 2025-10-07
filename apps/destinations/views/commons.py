from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from apps.master import util


def get_paginated_data(request, serializer_class, queryset, page_size=10):
    paginator = PageNumberPagination()
    paginator.page_size = page_size
    paginated_queryset = paginator.paginate_queryset(queryset, request)
    data = serializer_class(paginated_queryset, many=True).data
    count = queryset.count()

    all_data = {
        "data": data,
        "count": count
    }
    return all_data


def get_dynamic_filter(request):

    filter_params = request.query_params.copy()
    filter_params.pop('page', None)

    if not filter_params:
        return None

    q_objects = Q()

    for k, v in filter_params.items():
        k = k + '__iexact'
        q_objects.add(Q(**{k: v}), Q.AND)

    return q_objects


def get_api_response(request, model_class, serializer_class, pk=None, slug=None, with_pagination=False, page_size=10):

    q_objects = get_dynamic_filter(request)

    if pk:
        obj = model_class.objects.get(pk=pk)
        serializer = serializer_class(obj)
        return Response(util.success(None, serializer.data))
    elif slug:
        obj = model_class.objects.get(slug=slug)
        serializer = serializer_class(obj)
        return Response(util.success(None, serializer.data))
    elif q_objects:
        queryset = model_class.objects.filter(q_objects)
        if with_pagination:
            data = get_paginated_data(request, serializer_class, queryset)
        else:
            data = serializer_class(queryset, many=True).data
        return Response(util.success(None, data))

    else:
        queryset = model_class.objects.filter()
        if with_pagination:
            data = get_paginated_data(request, serializer_class, queryset, page_size)
        else:
            data = serializer_class(queryset, many=True).data
        return Response(util.success(None, data))
