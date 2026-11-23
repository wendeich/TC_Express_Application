from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response


class HealthView(APIView):
    """ Tests database connection and returns a simple response. """
    def get(self, request):
        with connection.cursor() as cur:
            cur.execute("SELECT Product_ID, Product_Name, Quantity FROM PRODUCT")
            rows = cur.fetchall()

        for row in rows:
            print(row)          # appears in the runserver terminal

        return Response({"status": "ok", "products": len(rows)})
