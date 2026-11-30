from django.db import connection, transaction
from decimal import Decimal
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from store import tcgdex
from store.services import cards, products, functions
import store.constants as constants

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
                role = constants.MANAGER_ROLE
            else:
                cur.execute("SELECT 1 FROM CLERK WHERE User_ID = %s", [user_id])
                role = constants.CLERK_ROLE if cur.fetchone() else constants.CUSTOMER_ROLE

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

class AddCardProductView(APIView):
    """ POST /api/products/cards {"variant_id": {#}, "price": {#}, "image_url": "{image_url}", 
    "grading_company": "{grading_company}", "grade": {grade}} adds a SINGLE_CARD product to the
    database """
    def post(self, request):
        variant_id = request.data.get("variant_id")
        price = request.data.get("price")
        grading_company = request.data.get("grading_company")
        grade = request.data.get("grade")
        image_url = request.data.get("image_url")

        if variant_id is None or price is None:
            return Response({"error": "variant_id and price are required"},
                            status=status.HTTP_400_BAD_REQUEST)
        
        try:
            result = products.add_card_as_product(variant_id, price, grading_company, grade, image_url)
        except products.VariantNotFoundError as e:
            return Response({"error": f"Variant not found: {variant_id}"}, status=status.HTTP_404_NOT_FOUND)
        except products.ProductError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_201_CREATED)

# Trades

class TradeCreateView(APIView):
    """ POST /api/trades {"customer_id": {#}, "employee_id": {#},
        "items_in": [{"product_id": {#}, "quantity": {#}}], "items_out": [{"product_id": {#}, "quantity": {#}}],
        "rule_id": {#} (OPTIONAL), "notes": {TEXT} (OPTIONAL)}
        
        creates a PENDING trade and values it """
    def post(self, request):
        data = request.data
        try:
            customer_id = _id_required_response(data, "customer_id")
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent
            cards = _trade_cards(data)
            rule_ids = _optional_trade_rule(data)

            with transaction.atomic():
                transaction_id = functions.create_trade(customer_id, employee_id, 0, cards)
                result = functions.apply_trade_valuation(transaction_id, rule_ids, data.get("notes"))
        except ValueError as e:
            return _error_response(e)

        return Response(result, status=status.HTTP_201_CREATED)

class TradeValuationView(APIView):
    """ POST /api/trades/<id>/valuation {"rule_id": {#} (OPTIONAL), "notes": {TEXT} (OPTIONAL)}

        values a PENDING trade again """
    def post(self, request, transaction_id):
        try:
            result = functions.apply_trade_valuation(
                    transaction_id, _optional_trade_rule(request.data), request.data.get("notes")
                )
        except ValueError as e:
            return _error_response(e)

        return Response(result)

class TradeApproveView(APIView):
    """ POST /api/trades/<id>/approve {"approver_id": {#}}

        managers approve any amount; clerks up to their Approval_Limit """
    def post(self, request, transaction_id):
        try:
            approver_id = _id_required_response(request.data, "approver_id")    # TODO: login dependent
            new_status = functions.approve_trade(transaction_id, approver_id)
        except ValueError as e:
            return _error_response(e)
        body = {"transaction_id": transaction_id, "approval_status": new_status}
        if new_status == constants.TRADE_PENDING:
            body["message"] = "Offer is over your approval limit; a manager must approve it"

        return Response(body)

class TradeRejectView(APIView):
    """ POST /api/trades/<id>/reject {"approver_id": {#}} 
    
        rejects a PENDING trade """
    def post(self, request, transaction_id):
        try:
            approver_id = _id_required_response(request.data, "approver_id")    # TODO: login dependent
            functions.reject_trade(transaction_id, approver_id)
        except ValueError as e:
            return _error_response(e)
            
        return Response({"transaction_id": transaction_id, "approval_status": constants.TRADE_REJECTED})

class PendingTradesView(APIView):
    """ GET /api/trades/pending: trades waiting for approval """
    def get(self, request):
        return Response(functions.view_pending_trades())

class TradeCompleteView(APIView):
    """ POST /api/trades/<id>/complete {"employee_id": {#}},
        "payments": [{"payment_type": "CASH", "amount_paid": {#}}]}

        store credit is added automatically when the store owes the customer """
    def post(self, request, transaction_id):
        try:
            employee_id = _id_required_response(request.data, "employee_id")    # TODO: login dependent
            payments = request.data.get("payments") or []
            if not isinstance(payments, list):
                raise ValueError("payments must be a list")
            for p in payments:
                if not isinstance(p, dict) or p.get("payment_type") not in constants.PAYMENT_TYPES \
                        or p.get("amount_paid") is None:
                    raise ValueError(f"each payment needs a payment_type and an amount_paid")
            receipt_no = functions.complete_trade(transaction_id, employee_id, payments)
        except ValueError as e:
            return _error_response(e)

        return Response({"transaction_id": transaction_id, "receipt_no": receipt_no})

# Helpers for errors, trade value checks, sales

def _error_response(e):
    """ Originates from functions.py, 404 if not found, 400 otherwise """
    code = status.HTTP_404_NOT_FOUND if "not found" in str(e) else status.HTTP_400_BAD_REQUEST

    return Response({"error": str(e)}, status=code)

def _id_required_response(data, key):
    """ Validates for required transaction_id """
    value = data.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{key} must be a positive number greater than 0")

    return value

def _optional_trade_rule(data):
    """ Validates for optional trade_rule_id """
    value = data.get("rule_id")
    if value is not None:
        return [_id_required_response(data, "rule_id")]

    return None

def _trade_cards(data):
    """ Validates that there are valid cards in the trade list"""
    cards = []

    for key, direction in(("items_in", constants.ITEM_DIRECTION_IN), 
                          ("items_out", constants.ITEM_DIRECTION_OUT)):

        items = data.get(key) or []
        if not isinstance(items, list):
            raise ValueError(f"{key} must be a list")
        for item in items:
            if not isinstance(item, dict):
                raise ValueError(f"each item in {key} must have product_id and quantity")

            # add card to list, with product id and quantity defaults to 1 if not given
            cards.append({
                "product_id": _id_required_response(item, "product_id"),
                "quantity": _id_required_response(item, "quantity") if "quantity" in item else 1,
                "direction": direction
            })

    # validate that the store is getting a card for a trade
    if not any(c["direction"] == constants.ITEM_DIRECTION_IN for c in cards):
        raise ValueError("at least one item_in is required for a trade")

    return cards

def _sale_items(data):
    """ Validates that there are valid items in the sale list"""
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a list that is non empty")

    result = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each item must have product_id and quantity")

        # add item to list, with product id and quantity defaults to 1 if not given
        result.append({
            "product_id": _id_required_response(item, "product_id"),
            "quantity": _id_required_response(item, "quantity") if "quantity" in item else 1
        })

    return result

def _payment_items(data):
    """ Validates that there are valid payments in the payment list"""
    payments = data.get("payments") or []
    if not isinstance(payments, list):
        raise ValueError("payments must be a list")
    for p in payments:
        if not isinstance(p, dict) or p.get("payment_type") not in constants.PAYMENT_TYPES or p.get("amount_paid") is None:
            raise ValueError("each payment needs a payment_type and an amount_paid")

    return payments

def check_in_stock(items):
    """ Checks that all items in the sale are in stock, raise ValueError if not """
    with connection.cursor() as cur:
        for item in items:
            cur.execute("SELECT Product_Name, Quantity "
                        "FROM PRODUCT "
                        "WHERE Product_ID = %s", 
                        [item["product_id"]])

            row = cur.fetchone()
            if row is None:
                raise ValueError(f"product {item['product_id']} not found")

            name, store_stock = row
            if store_stock < item["quantity"]:
                raise ValueError(f"{name} is out of stock; only {store_stock} available")

def _lock_pending_sale(cur, transaction_id):
    """ Locks a pending sale row for update, raises ValueError if not found or not pending """
    cur.execute(
        "SELECT st.Total_Amount, st.Customer_ID, st.Status "
        "FROM STORE_TRANSACTION st "
        "JOIN SALE s ON st.Transaction_ID = s.Transaction_ID "
        "WHERE st.Transaction_ID = %s FOR UPDATE",
        [transaction_id],
    )

    row = cur.fetchone()
    if row is None:
        raise ValueError("sale not found")
    
    total_amount, customer_id, transaction_status = row
    if transaction_status != constants.TRANSACTION_PENDING:
        raise ValueError(f"sale is {transaction_status}; only pending sales can be completed")

    return total_amount, customer_id