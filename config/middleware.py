from django.utils.cache import add_never_cache_headers


class PrivatePagesMiddleware:
    """
    Tell browsers and other servers not to keep copies of any page.

    - On a shared computer, pressing the Back button after logging out must not
      show the previous student's financial records.
    - A service that passes pages on, such as Netlify, must never store one
      student's page and show it to someone else.

    CSS files are not affected.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        add_never_cache_headers(response)
        return response
