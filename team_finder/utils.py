from django.core.paginator import Paginator

from .constants import DEFAULT_PAGE, PAGE_SIZE


def paginate(queryset, page_number=DEFAULT_PAGE):
    return Paginator(queryset, PAGE_SIZE).get_page(page_number)
