from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status;
from store import tcgdex
from store.services import cards


class HealthView(APIView):
    """ Tests database connection and returns a simple response. """
    def get(self, request):
        with connection.cursor() as cur:
            cur.execute("SELECT Product_ID, Product_Name, Quantity FROM PRODUCT")
            rows = cur.fetchall()

        for row in rows:
            print(row)          # appears in the runserver terminal

        return Response({"status": "ok", "products": len(rows)})

class ProductListView(APIView):
    """ Returns a list of all products in the database """
    def get(self, request):
        with connection.cursor() as cur:
            cur.execute("SELECT Product_ID, Product_Name, Price, Quantity, Image_URL " 
                        "FROM PRODUCT ORDER BY Product_Name"
                        )
            cols = [c[0] for c in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        return Response(rows)

class LoginView(APIView):
    """ Checks email/password and returns the user_id, name, and role """
    def post(self, request):
        email = request.data.get("email", "")
        password = request.data.get("password", "")

        if not email or not password:
            return Response({"error": "Email and password are required"},
                            status=status.HTTP_400_BAD_REQUEST)

        with connection.cursor() as cur:
            cur.execute(
                "SELECT User_ID, F_Name FROM USER_ACCOUNT WHERE Email = %s AND Pass_Hash = %s",
                [email, password] )
            
            row = cur.fetchone()
            if row is None:
                return Response({"error": "Invalid email or password"},
                                status=status.HTTP_401_UNAUTHORIZED)
            user_id, name = row

            cur.execute("SELECT 1 FROM MANAGER WHERE User_ID = %s", [user_id])
            if cur.fetchone():
                role = "manager"
            else:
                cur.execute("SELECT 1 FROM CLERK WHERE User_ID = %s", [user_id])
                role = "clerk" if cur.fetchone() else "customer"

        return Response({"user_id": user_id, "name": name, "role": role})

class TCGDexSearchView(APIView):
    """ GET tcgdex/search?name={name_here} search TCGDex for add cards functionality """
    def get(self, request):
        name = request.query_params.get("name", "").strip()
        if not name:
            return Response({"error": "Name parameter is required; ?name="},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            return Response({"results": tcgdex.search_card(name)})
        except tcgdex.APIError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

            
class ImportCardView(APIView):
    """ POST /api/cards/import {"external_id": "{external_id}"} saves a card and price into the DB """
    def post(self, request):
        external_id = str(request.data.get("external_id") or "").strip()
        if not external_id:
            return Response({"error": "external_id is required"},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            result = cards.import_card(external_id)
        except tcgdex.CardNotFoundError:
            return Response({"error": f"Card with external_id '{external_id}' not found"},
                            status=status.HTTP_404_NOT_FOUND)
        except tcgdex.APIError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)
        
        created = status.HTTP_201_CREATED if result["card_created"] else status.HTTP_200_OK

        return Response(result, status=created)