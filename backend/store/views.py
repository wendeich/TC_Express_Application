from django.contrib.contenttypes import fields
from django.db import connection, transaction
from decimal import Decimal
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from store import tcgdex
from store.services import cards, products, functions
import store.constants as constants
import store.services.valuation as valuation

class HealthView(APIView):
    """ Tests database connection and returns a simple response. """
    def get(self, request):
        with connection.cursor() as cur:
            cur.execute("SELECT Product_ID, Product_Name, Quantity FROM PRODUCT")
            rows = cur.fetchall()

        for row in rows:
            print(row)          # appears in the runserver terminal

        return Response({"status": "ok", "products": len(rows)})

# Product Views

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

    def post(self, request):
        """ POST /api/products {"employee_id": "{#}", "product_name": "{text}", "price": {#}, 
        "quantity": {#}, "image_url": "{url} (OPTIONAL), "product_type": "pack" | "non_card", 
        "pack_type": {text} | "category": {text}}

        adds a non card product to the database, validates values"""
        data = request.data
        try:
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent
            if not _is_staff(employee_id):
                return Response({"error": "only staff can add products"}, status=status.HTTP_403_FORBIDDEN)
            
            product_type = data.get("product_type")
            if product_type not in (constants.PRODUCT_TYPE_PACK, constants.PRODUCT_TYPE_NON_CARD):
                raise ValueError("product_type must be 'pack' or 'non_card'; for single cards: POST /api/products/cards")

            type_key = "pack_type" if product_type == constants.PRODUCT_TYPE_PACK else "category"
            type_info = {type_key: _text_required_response(data, type_key, 50)}

            name = _text_required_response(data, "product_name", 200)
            price = _price(data)
            quantity = data.get("quantity", 0)
            
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise ValueError("quantity must be a whole number 0 or greater")
            
            image_url = data.get("image_url")
            if image_url is not None and (not isinstance(image_url, str) or len(image_url) > 500):
                raise ValueError("image_url must be a string of 500 characters at most")

            with transaction.atomic():
                # start with 0 stock then restock if quantity > 0
                product_id = functions.add_product(name, price, 0, image_url, product_type, type_info)
                if quantity > 0:
                    functions.restock_product(product_id, employee_id, quantity)
            
        except ValueError as e:
            return _error_response(e)

        return Response({
            "product_id": product_id, 
            "product_name": name, 
            "price": price,
            "quantity": quantity,
            "product_type": product_type,
            **type_info}, #python dictionary unpacking; copying key value from type_info into response
            status=status.HTTP_201_CREATED
        )

class ProductDetailsView(APIView):
    """
    GET /api/products/<id> 
    
    Returns the details of a single product by product_id """
    def get(self, request, product_id):
        product = functions.view_product_details(product_id)
        if product is None:
            return _error_response(ValueError("product not found"))
        
        # product details
        with connection.cursor() as cur:
            cur.execute(
                "SELECT CASE WHEN sc.Product_ID IS NOT NULL THEN 'single' "
                "WHEN sp.Product_ID IS NOT NULL THEN 'pack' "
                "WHEN nc.Product_ID IS NOT NULL THEN 'non_card' END AS Product_Type, "
                "c.Collector_Number, c.Rarity, "
                "v.Finish, v.Language, "
                "sc.Grading_Company, sc.Grade, "
                "sp.Pack_Type, "
                "nc.Category "
                "FROM PRODUCT p "
                "LEFT JOIN SINGLE_CARD sc ON sc.Product_ID = p.Product_ID "
                "LEFT JOIN CARD_VARIANT v ON v.Variant_ID = sc.Variant_ID "
                "LEFT JOIN CARD c ON c.Card_ID = v.Card_ID "
                "LEFT JOIN SEALED_CARD_PACK sp ON sp.Product_ID = p.Product_ID "
                "LEFT JOIN NON_CARD_PRODUCT nc ON nc.Product_ID = p.Product_ID "
                "WHERE p.Product_ID = %s",
                [product_id]
                )
            product.update(functions._one(cur))

        return Response(product)

    def delete(self, request, product_id):
        """ DELETE /api/products/<id> {"employee_id": {#}} 
        
        deletes a product from the store database """
        try:
            employee_id = _id_required_response(request.data, "employee_id")    # TODO: login dependent
            if not _is_staff(employee_id):
                return Response({"error": "only staff can delete products"}, status=status.HTTP_403_FORBIDDEN)
            
            # product must exist to be deletable
            with transaction.atomic(), connection.cursor() as cur:
                # as with other functions, lock the PRODUCT table for updates
                cur.execute("SELECT 1 FROM PRODUCT WHERE Product_ID = %s FOR UPDATE", [product_id])
                if cur.fetchone() is None:
                    raise ValueError("product not found")

            functions.delete_product(product_id)
        except ValueError as e:
            return _error_response(e)

        return Response({"product_id": product_id, "deleted": True})

class ProductPriceUpdateView(APIView):
    """ POST /api/products/<id>/price {"employee_id": {#}, "price": {#}} 
    
    change shelf price """
    def post(self, request, product_id):
        data = request.data
        try:
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent
            if not _is_staff(employee_id):
                return Response({"error": "only staff can change shelf prices"}, status=status.HTTP_403_FORBIDDEN)
            
            price = _price(data)

            with transaction.atomic(), connection.cursor() as cur:
                # lock the product row for update
                cur.execute("SELECT Price FROM PRODUCT WHERE Product_ID = %s FOR UPDATE", [product_id])
                row = cur.fetchone()
                if row is None:
                    raise ValueError("product not found")
                
                functions.edit_product_price(product_id, price)
        except ValueError as e:
            return _error_response(e)

        return Response({"product_id": product_id, "old_price": row[0], "price": price})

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
            role = _get_role(user_id)
        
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

# Registration
class RegisterView(APIView):
    """ POST /api/register {"f_name": "{first_name}", "l_name": "{last_name}", 
        "phone_num": "{phone_number}" "email": "{email}", "password": "{password}"}
        
        creates a new customer user account """
    def post(self, request):
        data = request.data
        
        try:
            fields = {key: _text_required_response(data, key, max_len) for key, max_len in
                      (("f_name", 50), ("l_name", 50), ("phone_num", 12), ("email", 100), ("password", 255))}
        
            if "@" not in fields["email"]:
                raise ValueError("email must be a valid email address")
            
            # UNIQUE constraint on USER_ACCOUNT sends 409, but we can return 400 with error message
            with connection.cursor() as cur:
                cur.execute("SELECT 1 FROM USER_ACCOUNT WHERE Email = %s", [fields["email"]])
                if cur.fetchone():
                    raise ValueError("email is already registered")

            user_id = functions.register_customer(
                fields["f_name"],
                fields["l_name"],
                fields["phone_num"],
                fields["email"],
                fields["password"]
            )

        except ValueError as e:
            return _error_response(e)

        return Response({"user_id": user_id, "name": fields['f_name'], "role": constants.CUSTOMER_ROLE}, status=status.HTTP_201_CREATED)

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
            payments =_payment_items(request.data)  # validates payments
            receipt_no = functions.complete_trade(transaction_id, employee_id, payments)
        except ValueError as e:
            return _error_response(e)

        return Response({"transaction_id": transaction_id, "receipt_no": receipt_no})

# SAles views

class CreateSaleView(APIView):
    """ POST /api/sales {"customer_id": {#}, "employee_id": {#},
        "items": [{"product_id": {#}, "quantity": {#}} ...], 
        "payments": [{"payment_type": "CASH", "amount_paid": {#}} ...]}

        creates a PENDING sale and checks that the items are in stock """
    def post(self, request):
        data = request.data
        try:
            customer_id = _id_required_response(data, "customer_id")
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent
            
            items = _sale_items(data)

            _check_in_stock(items)

            transaction_id = functions.create_in_store_sale(customer_id, employee_id, items)
        except ValueError as e:
            return _error_response(e)

        total = functions.recalculate_transaction_total(transaction_id)

        return Response({"transaction_id": transaction_id, "total_amount": total},
                        status=status.HTTP_201_CREATED)

    def get(self, request):
        """ Lists sales; optional ?status=PENDING|COMPLETED|VOIDED """
        status_filter = request.query_params.get("status")
        sql = """
            SELECT t.Transaction_ID, t.Customer_ID, t.Employee_ID,
                CONCAT(u.F_Name, ' ', u.L_Name) AS Customer_Name,
                t.Transaction_Date, t.Total_Amount, t.Status, t.Receipt_No,
                EXISTS (SELECT 1 FROM TRANSACTION_RETURN r
                        WHERE r.Sale_ID = t.Transaction_ID) AS Already_Returned,
                (SELECT COALESCE(SUM(ti.Transaction_Quantity), 0)
                    FROM TRANSACTION_ITEM ti
                    WHERE ti.Transaction_ID = t.Transaction_ID) AS Item_Count
            FROM STORE_TRANSACTION t
            JOIN SALE s ON s.Transaction_ID = t.Transaction_ID
            JOIN USER_ACCOUNT u ON u.User_ID = t.Customer_ID
        """
        params = []
        if status_filter:
            sql += " WHERE t.Status = %s"
            params.append(status_filter.upper())
        sql += " ORDER BY t.Transaction_Date DESC"

        with connection.cursor() as cur:
            cur.execute(sql, params)
            cols = [c[0] for c in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        return Response(rows)

class CompleteSaleView(APIView):
    """ POST /api/transactions/<id>/complete {"employee_id": {#},
        "payments": [{"payment_type": "CASH", "amount_paid": {#}} ...]}

        completes a PENDING sale and checks that the payments are sufficient """
    def post(self, request, transaction_id):
        data = request.data
        try:
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent
            payments = _payment_items(data)

            with transaction.atomic(), connection.cursor() as cur:
                total, customer_id = _lock_pending_sale(cur, transaction_id)

                for p in payments:
                    functions.record_payment(transaction_id, p["payment_type"], p["amount_paid"], customer_id)
                
                # reutnrs formatted receipt number as per format below
                receipt_no = functions.complete_sale(transaction_id, employee_id, f"R-{transaction_id:06d}")
        except ValueError as e:
            return _error_response(e)
        
        paid = sum(Decimal(str(p["amount_paid"])) for p in payments)

        return Response({"transaction_id": transaction_id, "receipt_no": receipt_no, "total": total, "paid": paid})

# should this record employee id?
class VoidTransactionView(APIView):
    """ POST /api/transactions/<id>/void {"employee_id": {#}}
    
        voids a PENDING sale or an uncompelted trade; trades are REJECTED and status VOIDED"""
    def post(self, request, transaction_id):
        try:
            with transaction.atomic(), connection.cursor() as cur:
                # lock the transaction row with for update
                cur.execute("SELECT Status "
                            "FROM STORE_TRANSACTION "
                            "WHERE Transaction_ID = %s FOR UPDATE", 
                            [transaction_id])
                row = cur.fetchone()
                if row is None:
                    raise ValueError("transaction not found")
                status_ = row[0]
                if status_ != constants.TRANSACTION_PENDING:
                    raise ValueError(f"transaction is {status_}; only pending transactions can be voided")

                # validate trade or sale, reject or void as applicable
                cur.execute("SELECT Approval_Status "
                            "FROM TRADE "
                            "WHERE Transaction_ID = %s",
                            [transaction_id]
                            )
                
                employee_id = _id_required_response(request.data, "employee_id")    # TODO: login dependent
                trade = cur.fetchone()

                if trade and trade[0] == constants.TRADE_PENDING:
                    functions.reject_trade(transaction_id, employee_id) # pending trades are rejected and status set to voided
                else:
                    functions.void_transaction(transaction_id) # pending sales are voided and set back to pending            
        except ValueError as e:
            return _error_response(e)

        return Response({"transaction_id": transaction_id, "status": constants.TRANSACTION_VOIDED})
    

class ReceiptView(APIView):
    """ GET /api/transactions/<id>/receipt
    
    returns the receipt for a completed transaction """
    def get(self, request, transaction_id):
        try:
            receipt = functions.view_receipt(f"R-{transaction_id:06d}")
        except ValueError as e:
            return _error_response(e)

        if receipt is None:
            return Response({"error": f"receipt {transaction_id} not found"}, status=status.HTTP_404_NOT_FOUND)

        return Response(receipt)

class TradeDetailsView(APIView):
    """ GET /api/trades/<id> 
    
    returns the details of a trade (customer, items, valuation notes, rules) """
    def get(self, request, transaction_id):
        with connection.cursor() as cur:

            # gets trade details
            cur.execute(
                "SELECT st.Transaction_ID, st.Transaction_Date, st.Status, st.Total_Amount, st.Receipt_No,  "
                "st.Customer_ID, CONCAT(c.F_Name, ' ', c.L_Name) AS Customer_Name, "
                "st.Employee_ID, CONCAT(e.F_Name, ' ', e.L_Name) AS Employee_Name, "
                "t.Offer_Amount, t.Approval_Status, "
                "t.Approver_ID, CONCAT(a.F_Name, ' ', a.L_Name) AS Approver_Name "
                "FROM TRADE t "
                "JOIN STORE_TRANSACTION st ON t.Transaction_ID = st.Transaction_ID "
                "JOIN USER_ACCOUNT c ON st.Customer_ID = c.User_ID "
                "LEFT JOIN USER_ACCOUNT e ON e.User_ID= st.Employee_ID "
                "LEFT JOIN USER_ACCOUNT a ON a.User_ID = t.Approver_ID "
                "WHERE t.Transaction_ID = %s",
                [transaction_id]
            )
            trade = functions._one(cur)
            if trade is None:
                return _error_response(ValueError("trade not found"))

            # gets the items in the trade
            cur.execute(
                "SELECT ti.Line_No, ti.Item_Direction, ti.Product_ID, p.Product_Name, p.Image_URL, "
                "ti.Transaction_Quantity, ti.Unit_Price, p.Quantity AS Store_Stock "
                "FROM TRANSACTION_ITEM ti "
                "JOIN PRODUCT p ON ti.Product_ID = p.Product_ID "
                "WHERE ti.Transaction_ID = %s ORDER BY ti.Line_No",
                [transaction_id]
            )
            items = functions._rows(cur)

            # gets the valuation notes for the trade
            cur.execute(
                "SELECT Valuation_ID, Valuation_Notes "
                "FROM TRADE_VALUATION "
                "WHERE Transaction_ID = %s",
                [transaction_id]
            )
            valuation_details = functions._one(cur)

            if valuation_details:
                # gets the valuation rules applied to the trade
                cur.execute(
                    "SELECT r.Rule_ID, r.Base_Margin, r.Demand_Multiplier, r.Supply_Multiplier "
                    "FROM VAL_RULES_APPLICATION a "
                    "JOIN VALUATION_RULES r ON r.Rule_ID = a.Rule_ID "
                    "WHERE a.Valuation_ID = %s",
                    [valuation_details["Valuation_ID"]],
                )
                valuation_details["rules"] = functions._rows(cur)

        return Response({"trade": trade, "items": items, "valuation_details": valuation_details})

# Valuation rules view
class ValuationRulesView(APIView):

    def get(self, request):
        """ GET /api/rules 
        
        returns a list of all valuation rules """
        # gets val rules in descending order of rule_id so we get newest first
        rules = sorted(functions.view_valuation_rules(), key=lambda r: r["Rule_ID"], reverse=True)

        for i, rule in enumerate(rules):
            margin = Decimal(str(rule["Base_Margin"]))
            demand = Decimal(str(rule["Demand_Multiplier"]))
            supply = Decimal(str(rule["Supply_Multiplier"]))
            
            rule["Rule_Factor"] = valuation.rule_factor(margin, demand, supply)
            rule["Is_Default"] = (i == 0)  # first rule is the default

        return Response(rules)

    def post(self, request):
        """ POST /api/rules {"manager_id": {#}, "base_margin": {#}, "demand_multiplier": {#}, "supply_multiplier": {#}}
        
        adds a new valuation rule """
        data = request.data
        try:
            manager_id = _id_required_response(data, "manager_id")    # TODO: login dependent
            base_margin = _rule_number(data, "base_margin")
            demand_multiplier = _rule_number(data, "demand_multiplier", default=1)
            supply_multiplier = _rule_number(data, "supply_multiplier", default=1)

            # additional specific validation for the rule values
            if base_margin >= 1:
                raise ValueError("base_margin must be between 0 and less than 1")
            if demand_multiplier == 0 or supply_multiplier == 0:
                raise ValueError("demand_multiplier and supply_multiplier must be greater than 0")

            if not _is_manager(manager_id):
                return Response({"error": "only managers can add valuation rules"}, status=status.HTTP_403_FORBIDDEN)

            rule_id = functions.add_valuation_rule(manager_id, supply_multiplier, demand_multiplier, base_margin)
        except ValueError as e:
            return _error_response(e)

        return Response({
            "Rule_ID": rule_id,
            "User_ID": manager_id,
            "Base_Margin": base_margin,
            "Demand_Multiplier": demand_multiplier,
            "Supply_Multiplier": supply_multiplier,
            "Rule_Factor": valuation.rule_factor(base_margin, demand_multiplier, supply_multiplier),
            "Is_Default": True},
            status=status.HTTP_201_CREATED)

# Inventory views
class InventoryView(APIView):
    """ GET /api/inventory 
    
    returns a list of all products and their stock levels """
    def get(self, request):
        return Response(functions.view_inventory())
    
class RestockView(APIView):
    """ POST /api/products/<id>/restock {"product_id": {#}, "quantity": {#}, "employee_id": {#}}
    
    adds stock to a product """
    def post(self, request, product_id):
        data = request.data
        try:
            quantity = _id_required_response(data, "quantity")
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent

            new_quantity = functions.restock_product(product_id, employee_id, quantity)
        except ValueError as e:
            return _error_response(e)

        return Response({"product_id": product_id, "new_quantity": new_quantity})

class InventoryHistoryView(APIView):
    """ GET /api/inventory/history 
    
    returns the history of inventory changes """
    def get(self, request, product_id):
        return Response(functions.view_inventory_history(product_id))

# Returns

class LookupReturnsView(APIView):
    """ GET /api/returns/<receipt_no> 
    
    returns the details of a sale by receipt number"""
    def get(self, request, receipt_no):
        sale = functions.look_up_sale_by_receipt(receipt_no)

        if sale is None or not _is_sale(sale["transaction"]["Transaction_ID"]):
            return _error_response(ValueError(f"sale not found: receipt number {receipt_no}"))
        if sale["transaction"]["Status"] != constants.TRANSACTION_COMPLETED:
            return _error_response(ValueError(f"sale is not completed: receipt number {receipt_no}"))

        # get product names; additional logic
        with connection.cursor() as cur:
            cur.execute(
                "SELECT Product_ID, Product_Name "
                "FROM PRODUCT WHERE "
                "Product_ID IN (SELECT Product_ID FROM TRANSACTION_ITEM WHERE Transaction_ID = %s)",
                [sale["transaction"]["Transaction_ID"]]
                )
            names = dict(cur.fetchall())

        for item in sale["items"]:
            item["Product_Name"] = names.get(item["Product_ID"])

        return Response(sale)

class CreateReturnView(APIView):
    """ POST /api/returns {"receipt_no": {#}, "employee_id": {#}, "reason": {text} (OPTIONAL),
    "items": [{"product_id": {#}, "quantity": {#}} ...]}
    
    creates a return for a completed sale """
    def post(self, request):
        data = request.data
        try:
            receipt_no = data.get("receipt_no")
            if not isinstance(receipt_no, str) or not receipt_no.strip():
                raise ValueError("receipt_no is required")
            
            employee_id = _id_required_response(data, "employee_id")    # TODO: login dependent

            reason = data.get("reason")
            if reason is not None and (not isinstance(reason, str) or len(reason) > 255):
                raise ValueError("reason must be a string of at most 255 characters")

            items = _sale_items(data)
            if len({item["product_id"] for item in items}) != len(items):
                raise ValueError("duplicate product_id in items")

            with transaction.atomic(), connection.cursor() as cur:
                # lock the sale row and check that it is completed
                sale_id, sold = _lock_completed_sale(cur, receipt_no.strip())

                returned_items, refund = [], Decimal("0")
                # additional value validation
                for item in items:
                    line = sold.get(item["product_id"])
                    if line is None:
                        raise ValueError(f"product not found in sale: product_id {item['product_id']}")
                    if item["quantity"] > line["quantity"]:
                        raise ValueError(f"return quantity exceeds sold quantity for product_id {item['product_id']}")

                    returned_items.append({
                        "product_id": item["product_id"],
                        "quantity": item["quantity"],
                        "unit_price": line["unit_price"]
                    })

                    # refund is calculated per item price
                    refund += line["unit_price"] * item["quantity"]

                return_receipt_no = functions.process_return(sale_id, employee_id, reason, returned_items)

                # sets return amount as negative of original
                cur.execute(
                    "UPDATE STORE_TRANSACTION SET Total_Amount = %s WHERE Receipt_No = %s",
                    [-refund, return_receipt_no]
                ) 
        except ValueError as e:
            return _error_response(e)

        return Response({"sale_id": sale_id, "receipt_no": return_receipt_no, "refund": refund},
                        status=status.HTTP_201_CREATED)

# Employees
class EmployeeListView(APIView):
    def get(self, request):
        """ GET /api/employees?manager_id={#} 
        
        returns a list of all employees """
        try:
            manager_id = _query_id(request, "manager_id")
        except ValueError as e:
            return _error_response(e)
        
        if not _is_manager(manager_id):
            return Response({"error": "only managers can view employees"}, status=status.HTTP_403_FORBIDDEN)

        # get list of employees
        with connection.cursor() as cur:
            cur.execute("SELECT User_ID FROM MANAGER")
            managers = {row[0] for row in cur.fetchall()}

        employees = []
        for employee in functions.view_employees():
            employee.pop("Pass_Hash", None)  #NOTE currently not using pass hashes in project, DO NOT return in API response if implemented
            employee["Role"] = constants.MANAGER_ROLE if employee["User_ID"] in managers else constants.CLERK_ROLE # add a role field

            employees.append(employee)
        
        employees.sort(key=lambda e: e["User_ID"])  # sort by user_id
        
        return Response(employees)

    def post(self, request):
        """
        POST /api/employees {"manager_id": {#}, "f_name": "{first_name}", "l_name": "{last_name}",
        "phone_num": "{phone_number}", "email": "{email}", "password": "{password}"},
        "employee_num: {#}, "role": "{role}" | "manager", "approval_limit": {#} (OPTIONAL)}
       
        Creates a new employee; only a manager function
        """
        data = request.data
        try:
            manager_id = _id_required_response(data, "manager_id")    # TODO: login dependent
            if not _is_manager(manager_id):
                return Response({"error": "only managers can add employees"}, status=status.HTTP_403_FORBIDDEN)

            fields = {key: _text_required_response(data, key, max_len) for key, max_len in
                      (("f_name", 50), ("l_name", 50), ("phone_num", 12), ("email", 100),
                      ("password", 255), ("employee_num", 20))}
           
            if "@" not in fields["email"]:
               raise ValueError("email must be a valid email address")

            role = data.get("role")
            if role not in (constants.EMPLOYEE_ROLES):
                raise ValueError("role must be 'clerk' or 'manager'")
           
            approval_limit = _price(data, "approval_limit") if "approval_limit" in data else Decimal("0")

            # UNNIQUE sends 409 but we can return 400 with error message
            with connection.cursor() as cur:
               cur.execute("SELECT 1 FROM USER_ACCOUNT WHERE Email = %s", [fields["email"]])
               if cur.fetchone():
                   raise ValueError("email is already registered")
                
               cur.execute("SELECT 1 FROM EMPLOYEE WHERE Employee_Num = %s", [fields["employee_num"]])
               if cur.fetchone():
                   raise ValueError("employee_num is already registered")

            user_id = functions.add_employee(
                fields["f_name"],
                fields["l_name"],
                fields["phone_num"],
                fields["email"],
                fields["password"],
                fields["employee_num"],
                approval_limit,
                role
            )
        except ValueError as e:
            return _error_response(e)

        return Response({"user_id": user_id, "name": fields['f_name'], "employee_num": fields['employee_num'], 
                         "role": role, "approval_limit": approval_limit}, status=status.HTTP_201_CREATED) 
                        
                        
class ApprovalLimitUpdateView(APIView):
    """ POST /api/employees/<id>/approval_limit {"manager_id": {#}, "approval_limit": {#}}
    
    updates the approval limit for a clerk; only managers can update """
    def post(self, request, user_id):
        data = request.data
        try:
            manager_id = _id_required_response(data, "manager_id")    # TODO: login dependent
            if not _is_manager(manager_id):
                return Response({"error": "only managers can update approval limits"}, status=status.HTTP_403_FORBIDDEN)

            approval_limit = _price(data, "approval_limit")

            # check that employee exists
            with transaction.atomic(), connection.cursor() as cur:
                cur.execute("SELECT Approval_Limit FROM EMPLOYEE WHERE User_ID = %s FOR UPDATE", [user_id])
                row = cur.fetchone()
                if row is None:
                    raise ValueError("employee not found")

                functions.edit_approval_limit(user_id, approval_limit)
        except ValueError as e:
            return _error_response(e)

        return Response({"user_id": user_id, "old_approval_limit": row[0], "new_approval_limit": approval_limit})
        
# Customer
class OrderHistoryView(APIView):
    """ GET /api/orders?customer_id={#}
    
    returns a list of all completed, voided, pending sales, trades, returns for a customer along with the details """
    def get(self, request):
        try:
            customer_id = _query_id(request, "customer_id") #TODO login dependent
            if not _is_customer(customer_id):
                raise ValueError("customer not found")
        except ValueError as e:
            return _error_response(e)

        orders = functions.view_order_history(customer_id)
        
        # get transaction types per transaction_id for customer 
        with connection.cursor() as cur:
            cur.execute(
                "SELECT st.Transaction_ID, "
                "CASE WHEN s.Transaction_ID IS NOT NULL THEN 'sale' "
                "WHEN t.Transaction_ID IS NOT NULL THEN 'trade' "
                "WHEN r.Transaction_ID IS NOT NULL THEN 'return' END "
                "FROM STORE_TRANSACTION st "
                "LEFT JOIN SALE s ON s.Transaction_ID = st.Transaction_ID "
                "LEFT JOIN TRADE t ON t.Transaction_ID = st.Transaction_ID "
                "LEFT JOIN TRANSACTION_RETURN r ON r.Transaction_ID = st.Transaction_ID "
                "WHERE st.Customer_ID = %s",
                [customer_id],
            )
            types = dict(cur.fetchall())

            # get items for each transaction_id for customer, ordered by transaction_id and line_no
            cur.execute(
                "SELECT ti.Transaction_ID, ti.Line_No, ti.Item_Direction, ti.Product_ID, "
                "p.Product_Name, ti.Transaction_Quantity, ti.Unit_Price "
                "FROM TRANSACTION_ITEM ti "
                "JOIN PRODUCT p ON ti.Product_ID = p.Product_ID "
                "JOIN STORE_TRANSACTION st ON ti.Transaction_ID = st.Transaction_ID "
                "WHERE st.Customer_ID = %s ORDER BY ti.Transaction_ID, ti.Line_No",
                [customer_id],
            )

            items = {}
            # group transaction items by transaction_id
            for item in functions._rows(cur):
                items.setdefault(item.pop("Transaction_ID"), []).append(item)

            history = []
            for order in orders:
                order["Type"] = types.get(order["Transaction_ID"])

                # type is a sale and status is pending then this order has not been completed by an employee yet; continue
                if (order["Type"] == "sale" and order["Status"] == constants.TRANSACTION_PENDING and order["Employee_ID"] is None):
                    continue

                # add items to the order
                order["items"] = items.get(order["Transaction_ID"], [])
                history.append(order)

            history.sort(key=lambda o: (o["Transaction_Date"], o["Transaction_ID"]), reverse=True)  # sort by transaction date descending

        return Response(history)

class AccountView(APIView):
    """ GET /api/account?user_id={#}
    
    returns the account details for a user """
    def get(self, request):
        try:
            user_id = _query_id(request, "user_id") #TODO login dependent
        except ValueError as e:
            return _error_response(e)

        profile = functions.view_profile(user_id)
        if profile is None:
            return _error_response(ValueError("user not found"))

        profile.pop("Pass_Hash", None)  #NOTE currently not using pass hashes in project, DO NOT return in API response if implemented
        profile["Role"] = _get_role(user_id)  # add a role field

        if profile["Role"] != constants.CUSTOMER_ROLE:
            profile.pop("Store_Credit", None)  # only customers have store credit
            with connection.cursor() as cur:
                # get employee details
                cur.execute(
                    "SELECT Employee_Num, Approval_Limit "
                    "FROM EMPLOYEE "
                    "WHERE User_ID = %s", 
                    [user_id]
                )
                profile.update(functions._one(cur))

        return Response(profile)
                    
    def post(self, request):
        """ POST /api/account {"user_id": {#}, "phone_num": "{phone_number}"}
        
        updates the account details for a user, currently, only phone number can be updated """
        data = request.data
        try:
            user_id = _id_required_response(data, "user_id") #TODO login dependent
            phone_num = _text_required_response(data, "phone_num", 12)

            # have to check that the user exists
            with transaction.atomic(), connection.cursor() as cur:
                cur.execute("SELECT Phone_Num FROM USER_ACCOUNT WHERE User_ID = %s FOR UPDATE", [user_id])
                row = cur.fetchone()
                if row is None:
                    raise ValueError("user not found")

                functions.edit_profile(user_id, phone_num)
        except ValueError as e:
            return _error_response(e)

        return Response({"user_id": user_id, "old_phone_num": row[0], "new_phone_num": phone_num})

# Cart
class CartView(APIView):
    def get(self, request):
        """ GET /api/cart?customer_id={#}
        
        returns the cart for a customer """
        try:
            customer_id = _query_id(request, "customer_id") #TODO login dependent
            if not _is_customer(customer_id):
                raise ValueError("customer not found")
        except ValueError as e:
            return _error_response(e)

        return Response(functions.view_cart(customer_id))

    def post(self, request):
        """ POST /api/cart {"customer_id": {#}, "product_id": {#}, "quantity": {#}}
        
        adds onto the cart for a customer """
        data = request.data
        try:
            customer_id = _id_required_response(data, "customer_id") #TODO login dependent
            if not _is_customer(customer_id):
                raise ValueError("customer not found")

            product_id = _id_required_response(data, "product_id")
            quantity = _id_required_response(data, "quantity") if "quantity" in data else 1 # default to 1 if not provided

            with transaction.atomic(), connection.cursor() as cur:
                # check that it is a real product
                cur.execute("SELECT Product_Name, Quantity FROM PRODUCT WHERE Product_ID = %s", [product_id])
                row = cur.fetchone()
                if row is None:
                    raise ValueError("product not found")
                
                name, stock = row

                # get what is currently in the cart
                cart_id = functions._pending_sale(cur, customer_id)
                in_cart = 0
                if cart_id is not None:
                    # adds to cart quantity if product already in the cart
                    cur.execute(
                        "SELECT COALESCE(SUM(Transaction_Quantity), 0) "
                        "FROM TRANSACTION_ITEM "
                        "WHERE Transaction_ID = %s AND Product_ID = %s",
                        [cart_id, product_id]
                    )
                    in_cart = int(cur.fetchone()[0])

                # validate stock does not go negative
                if in_cart + quantity > stock:
                    raise ValueError(f"cannot add {quantity} of {name} to cart; only {stock - in_cart} available in stock")

                functions.add_item_to_cart(customer_id, product_id, quantity)
        except ValueError as e:
            return _error_response(e)

        return Response(functions.view_cart(customer_id), status=status.HTTP_201_CREATED)

class CartItemView(APIView):
    def delete(self, request, line_no):
        """ DELETE /api/cart/<line_no> {"customer_id": {#}}
        
        removes an item from the cart for a customer """
        try:
            customer_id = _id_required_response(request.data, "customer_id") #TODO login dependent
            if not _is_customer(customer_id):
                raise ValueError("customer not found")

            # only edit an open cart
            with transaction.atomic(), connection.cursor() as cur:
                cart_id = functions._pending_sale(cur, customer_id)
                if cart_id is None:
                    raise ValueError("cart is empty")
                
                # lock the cart item row with for update
                cur.execute("SELECT 1 FROM TRANSACTION_ITEM WHERE Transaction_ID = %s AND Line_No = %s FOR UPDATE",
                            [cart_id, line_no])
                row = cur.fetchone()
                if row is None:
                    raise ValueError("line not found in cart")
                
                functions.remove_item_from_cart(cart_id, line_no)
        except ValueError as e:
            return _error_response(e)

        return Response(functions.view_cart(customer_id))

# Various helper functions for use with endpoint views

def _get_role(user_id):
    """ Returns the role of a user: 'customer', 'clerk', or 'manager'"""
    if _is_manager(user_id):
        return constants.MANAGER_ROLE

    if _is_staff(user_id):
        return constants.CLERK_ROLE

    return constants.CUSTOMER_ROLE

def _is_customer(user_id):
    """ Checks if a user is a customer """
    with connection.cursor() as cur:
        cur.execute("SELECT 1 FROM CUSTOMER WHERE User_ID = %s", [user_id])
        return cur.fetchone() is not None

def _is_staff(user_id):
    """ Checks if a user is a clerk or manager """
    with connection.cursor() as cur:
        cur.execute("SELECT 1 FROM EMPLOYEE WHERE User_ID = %s", [user_id])
        return cur.fetchone() is not None

def _is_manager(user_id):
    """ Checks if a user is a manager """
    with connection.cursor() as cur:
        cur.execute("SELECT 1 FROM MANAGER WHERE User_ID = %s", [user_id])
        return cur.fetchone() is not None

def _query_id(request, key):
    """ Validates that a query string is a positive number"""
    value = request.query_params.get(key, "")

    if not value.isdigit() or int(value) < 1:
        raise ValueError(f"{key} must be a positive number greater than 0")

    return int(value) 
    
def _price(data, key="price"):
    """ Validates price value; with addition of checking value of approval limits"""
    value = data.get(key)

    if value is None:
        raise ValueError(f"{key} is required")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")

    price = Decimal(str(value))
    
    if not price.is_finite() or price < 0 or price >= Decimal("100000000"):
        raise ValueError(f"{key} must be a number between 0 and less than 100,000,000")
    if price != price.quantize(constants.CENTS):
        raise ValueError(f"{key} can have at most 2 decimal places")

    return price

def _rule_number(data, key, default=None):
    """ Validates rule number valuefor optional rule_id """
    value = data.get(key, default)

    if value is None:
        raise ValueError(f"{key} is required")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")

    number = Decimal(str(value))
    
    if not number.is_finite() or number < 0 or number >= 10:
        raise ValueError(f"{key} must be a number between 0 and 9.999")
    if number != number.quantize(Decimal("0.001")):
        raise ValueError(f"{key} can have at most 3 decimal places")

    return number 

def _text_required_response(data, key, max_len):
    """ Validates for required text fields for registration"""
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} is required")
    if key != "password":
       value = value.strip() 
    if len(value) > max_len:
        raise ValueError(f"{key} must be at most {max_len} characters long")

    return value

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
    # validation for payment and amount paid types and values
    for p in payments:
        if not isinstance(p, dict) or p.get("payment_type") not in constants.PAYMENT_TYPES or p.get("amount_paid") is None:
            raise ValueError("each payment needs a payment_type and an amount_paid")
        amount = p.get("amount_paid")
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("amount_paid must be a number greater than 0")

    return payments

def _check_in_stock(items):
    """ Checks that all items in the sale are in stock, raise ValueError if not """

    # can probably be done in functions.py as validation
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

    # can probably be done in functions.py as validation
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

def _lock_completed_sale(cur, receipt_no):
    """ Locks a completed sale row for update, raises ValueError if not found or not completed """

    cur.execute(
        "SELECT st.Transaction_ID, st.Status "
        "FROM STORE_TRANSACTION st "
        "JOIN SALE s ON s.Transaction_ID = st.Transaction_ID "
        "WHERE st.Receipt_No = %s FOR UPDATE",
        [receipt_no],
    )

    row = cur.fetchone()
    if row is None:
        raise ValueError(f"sale with receipt {receipt_no} not found")
    sale_id, sale_status = row
    if sale_status != constants.TRANSACTION_COMPLETED:
        raise ValueError(f"sale is {sale_status}; only completed sales can be refunded")
    
    # similar to _lock_pending_sale, we need to check if the sale has already been refunded then raise an error
    cur.execute(
        "SELECT 1 FROM TRANSACTION_RETURN WHERE Sale_ID = %s", [sale_id]
    )
    if cur.fetchone():
        raise ValueError(f"sale with receipt {receipt_no} has already been refunded")

    # get sold products in OUT lines
    cur.execute(
        "SELECT Product_ID, SUM(Transaction_Quantity), MIN(Unit_Price) "
        "FROM TRANSACTION_ITEM "
        "WHERE Transaction_ID = %s AND Item_Direction = %s GROUP BY Product_ID",
        [sale_id, constants.ITEM_DIRECTION_OUT],
    )

    sold = {pid: {"quantity": int(qty), "unit_price": price} for pid, qty, price in cur.fetchall()}

    return sale_id, sold

def _is_sale(transaction_id):
    """ Checks if a transaction is a sale or a trade, returns True if sale, False if trade """

    with connection.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM SALE WHERE Transaction_ID = %s", [transaction_id]
        )

        return cur.fetchone() is not None