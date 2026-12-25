from rest_framework.pagination import PageNumberPagination


class JobPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_page_size(self, request):
        if self.page_size_query_param and request.query_params.get(self.page_size_query_param):
            return super().get_page_size(request)
        settings_obj = getattr(request.user, "settings", None)
        if settings_obj and settings_obj.default_page_size:
            return min(settings_obj.default_page_size, self.max_page_size)
        return self.page_size
