from rest_framework.pagination import PageNumberPagination


def get_paginated_queryset(queryset, request, page_size=10):
    paginator = PageNumberPagination()
    paginator.page_size = page_size
    paginated_queryset = paginator.paginate_queryset(queryset=queryset, request=request)
    pagination_details = get_pagination_details(
        current_page=paginator.page.number, page_size=paginator.page_size, total_records=queryset.count()
    )
    return paginated_queryset, pagination_details


def get_pagination_details(current_page, page_size, total_records):
    page_count = float(total_records / page_size) if total_records else 1.0

    if page_count > 0:
        if int(str(page_count).split('.')[1]) > 0:
            page_count += 1

    page_count = int(page_count)

    return {'current_page': current_page, 'page_size': page_size, 'total_pages': page_count, 'total_records': total_records}
