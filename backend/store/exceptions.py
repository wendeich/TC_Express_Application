# Context: By default, Django return HTML pages for errors and React does not handle HTML as it expects JSON
# source: https://dev.to/engrmark/handling-404-and-500-errors-gracefully-in-django-with-custom-json-responses-32oh
import logging 

from django.conf import settings
from django.db import IntegrityError
from django.http import JsonResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)

def json_exception_handler(exc, context):
    """ Custom exception handler for Django REST Framework to return JSON """
    response = exception_handler(exc, context)

    if response is not None:
        data = response.data
        message = data.get("detail", data) if isinstance (data, dict) else data
        response.data = {"error": message}
        return response
    
    # if error is unhandled, return the default HTML
    logger.error("Unhandled error: %s", context["view"].__class__.__name__)

    # documentation: geeksforgeeks.org/python/integrityerror-in-django/
    # https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/409
    if isinstance(exc, IntegrityError):
        body = {"error": "Database integrity error; FK, UNIQUE, CHECK constraint violation"}
        code = status.HTTP_409_CONFLICT
    else:
        body = {"error": "Server error"}
        code = status.HTTP_500_INTERNAL_SERVER_ERROR

    # this prints out actual error when in DEBUG mode
    if settings.DEBUG:
        body["details"] = str(exc)
    return JsonResponse(body, status=code)

def custom_json_404(request, exception=None):
    """ Custom 404 error handler to return JSON """
    return JsonResponse({"error": "Not found"}, status=404)

def custom_json_500(request):
    """ Custom 500 error handler to return JSON """
    return JsonResponse({"error": "Server error"}, status=500)