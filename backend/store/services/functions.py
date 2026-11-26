# all the db functions from our function specs
from django.db import connection, transaction
import store.constants as constants


# little helpers so we dont repeat the dict(zip(...)) stuff everywhere
def _rows(cur):
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _one(cur):
    row = cur.fetchone()
    if not row:
        return None
    cols = [c[0] for c in cur.description]
    return dict(zip(cols, row))


# shared

def create_user_account(f_name, l_name, phone_num, email, pass_hash):
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO USER_ACCOUNT (F_Name, L_Name, Phone_Num, Email, Pass_Hash) "
            "VALUES (%s, %s, %s, %s, %s)",
            [f_name, l_name, phone_num, email, pass_hash],
        )
        return cur.lastrowid


def recalculate_transaction_total(transaction_id):
    # total is just sum of OUT line items
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE STORE_TRANSACTION SET Total_Amount = ("
            "  SELECT COALESCE(SUM(Transaction_Quantity * Unit_Price), 0) "
            "  FROM TRANSACTION_ITEM "
            "  WHERE Transaction_ID = %s AND Item_Direction = %s"
            ") WHERE Transaction_ID = %s",
            [transaction_id, constants.ITEM_DIRECTION_OUT, transaction_id],
        )
        cur.execute(
            "SELECT Total_Amount FROM STORE_TRANSACTION WHERE Transaction_ID = %s",
            [transaction_id],
        )
        return cur.fetchone()[0]


def record_payment(transaction_id, payment_type, amount_paid, customer_id=None):
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "INSERT INTO PAYMENT (Transaction_ID, Payment_Type, Amount_Paid) VALUES (%s, %s, %s)",
            [transaction_id, payment_type, amount_paid],
        )
        # store credit comes off the customer's balance
        if payment_type == constants.PAYMENT_TYPE_STORE_CREDIT and customer_id:
            cur.execute(
                "UPDATE CUSTOMER SET Store_Credit = Store_Credit - %s WHERE User_ID = %s",
                [amount_paid, customer_id],
            )
        cur.execute(
            "SELECT Total_Amount FROM STORE_TRANSACTION WHERE Transaction_ID = %s",
            [transaction_id],
        )
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT COALESCE(SUM(Amount_Paid), 0) FROM PAYMENT WHERE Transaction_ID = %s",
            [transaction_id],
        )
        paid = cur.fetchone()[0]
        return total - paid  # leftover balance


def update_inventory(product_id, user_id, quantity_change, item_id=None):
    # item_id is null when its a manual restock
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute("SELECT Quantity FROM PRODUCT WHERE Product_ID = %s", [product_id])
        row = cur.fetchone()
        if not row:
            raise ValueError("product not found")
        new_qty = row[0] + quantity_change
        if new_qty < 0:
            raise ValueError("quantity cannot go below 0")
        cur.execute(
            "INSERT INTO INVENTORY_UPDATE (Product_ID, Item_ID, User_ID, Quantity_Change) "
            "VALUES (%s, %s, %s, %s)",
            [product_id, item_id, user_id, quantity_change],
        )
        cur.execute(
            "UPDATE PRODUCT SET Quantity = Quantity + %s WHERE Product_ID = %s",
            [quantity_change, product_id],
        )
        return new_qty


# account management

def register_customer(f_name, l_name, phone_num, email, pass_hash):
    with transaction.atomic(), connection.cursor() as cur:
        user_id = create_user_account(f_name, l_name, phone_num, email, pass_hash)
        cur.execute("INSERT INTO CUSTOMER (User_ID) VALUES (%s)", [user_id])
        return user_id


def log_in(email, pass_hash):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT User_ID FROM USER_ACCOUNT WHERE Email = %s AND Pass_Hash = %s",
            [email, pass_hash],
        )
        row = cur.fetchone()
        if not row:
            return None
        user_id = row[0]

        # figure out role from manager/clerk tables, otherwise customer
        cur.execute("SELECT 1 FROM MANAGER WHERE User_ID = %s", [user_id])
        if cur.fetchone():
            role = constants.MANAGER_ROLE
        else:
            cur.execute("SELECT 1 FROM CLERK WHERE User_ID = %s", [user_id])
            role = constants.CLERK_ROLE if cur.fetchone() else constants.CUSTOMER_ROLE
        return {"user_id": user_id, "role": role}


def view_profile(user_id):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM USER_ACCOUNT LEFT JOIN CUSTOMER USING (User_ID) WHERE User_ID = %s",
            [user_id],
        )
        return _one(cur)


def edit_profile(user_id, phone_num):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE USER_ACCOUNT SET Phone_Num = %s WHERE User_ID = %s",
            [phone_num, user_id],
        )


# employee admin

def view_employees():
    with connection.cursor() as cur:
        cur.execute("SELECT * FROM EMPLOYEE JOIN USER_ACCOUNT USING (User_ID)")
        return _rows(cur)


def add_employee(f_name, l_name, phone_num, email, pass_hash, employee_num, approval_limit, role):
    with transaction.atomic(), connection.cursor() as cur:
        user_id = create_user_account(f_name, l_name, phone_num, email, pass_hash)
        cur.execute(
            "INSERT INTO EMPLOYEE (User_ID, Approval_Limit, Employee_Num) VALUES (%s, %s, %s)",
            [user_id, approval_limit, employee_num],
        )
        if role == constants.MANAGER_ROLE:
            cur.execute("INSERT INTO MANAGER (User_ID) VALUES (%s)", [user_id])
        else:
            cur.execute("INSERT INTO CLERK (User_ID) VALUES (%s)", [user_id])
        return user_id


def edit_approval_limit(user_id, new_limit):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE EMPLOYEE SET Approval_Limit = %s WHERE User_ID = %s",
            [new_limit, user_id],
        )


# product catalog

def search_products(keyword):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT Product_Name, Price, Quantity, Image_URL FROM PRODUCT "
            "WHERE Product_Name LIKE %s",
            [f"%{keyword}%"],
        )
        return _rows(cur)


def view_product_details(product_id):
    with connection.cursor() as cur:
        cur.execute("SELECT * FROM PRODUCT WHERE Product_ID = %s", [product_id])
        product = _one(cur)
        if product is None:
            return None
        cur.execute(
            "SELECT c.Card_Name, s.Set_Name, s.Set_Code, mp.Market_Value "
            "FROM SINGLE_CARD sc "
            "JOIN CARD_VARIANT v ON v.Variant_ID = sc.Variant_ID "
            "JOIN CARD c ON c.Card_ID = v.Card_ID "
            "JOIN CARD_SET s ON s.Set_Code = c.Set_Code "
            "LEFT JOIN CARD_MARKET_PRICE mp ON mp.Variant_ID = v.Variant_ID "
            "WHERE sc.Product_ID = %s "
            "ORDER BY mp.Last_Updated DESC LIMIT 1",
            [product_id],
        )
        card = _one(cur)
        if card:
            product.update(card)
        return product


def add_product(product_name, price, quantity, image_url, product_type, type_info):
    # type is single / pack / non_card, type_info has the extra fields
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "INSERT INTO PRODUCT (Product_Name, Price, Quantity, Image_URL) VALUES (%s, %s, %s, %s)",
            [product_name, price, quantity, image_url],
        )
        product_id = cur.lastrowid
        if product_type == "single":
            cur.execute(
                "INSERT INTO SINGLE_CARD (Product_ID, Variant_ID, Grading_Company, Grade) "
                "VALUES (%s, %s, %s, %s)",
                [product_id, type_info["variant_id"], type_info.get("grading_company"), type_info.get("grade")],
            )
        elif product_type == "pack":
            cur.execute(
                "INSERT INTO SEALED_CARD_PACK (Product_ID, Pack_Type) VALUES (%s, %s)",
                [product_id, type_info["pack_type"]],
            )
        else:
            cur.execute(
                "INSERT INTO NON_CARD_PRODUCT (Product_ID, Category) VALUES (%s, %s)",
                [product_id, type_info["category"]],
            )
        return product_id


def edit_product_price(product_id, new_price):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE PRODUCT SET Price = %s WHERE Product_ID = %s",
            [new_price, product_id],
        )


def delete_product(product_id):
    # dont delete if its already in a transaction / inventory history
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute("SELECT 1 FROM TRANSACTION_ITEM WHERE Product_ID = %s LIMIT 1", [product_id])
        if cur.fetchone():
            raise ValueError("product used in a transaction")
        cur.execute("SELECT 1 FROM INVENTORY_UPDATE WHERE Product_ID = %s LIMIT 1", [product_id])
        if cur.fetchone():
            raise ValueError("product used in an inventory update")
        # wipe subtype row first then the product itself
        for table in ("SINGLE_CARD", "SEALED_CARD_PACK", "NON_CARD_PRODUCT"):
            cur.execute(f"DELETE FROM {table} WHERE Product_ID = %s", [product_id])
        cur.execute("DELETE FROM PRODUCT WHERE Product_ID = %s", [product_id])


# cart and online orders

def _pending_sale(cur, customer_id):
    cur.execute(
        "SELECT st.Transaction_ID FROM STORE_TRANSACTION st "
        "JOIN SALE s ON s.Transaction_ID = st.Transaction_ID "
        "WHERE st.Customer_ID = %s AND st.Status = %s AND st.Employee_ID IS NULL "
        "ORDER BY st.Transaction_ID DESC LIMIT 1",
        [customer_id, constants.TRANSACTION_PENDING],
    )
    row = cur.fetchone()
    return row[0] if row else None


def add_item_to_cart(customer_id, product_id, quantity):
    with transaction.atomic(), connection.cursor() as cur:
        transaction_id = _pending_sale(cur, customer_id)
        if transaction_id is None:
            cur.execute(
                "INSERT INTO STORE_TRANSACTION (Customer_ID, Status) VALUES (%s, %s)",
                [customer_id, constants.TRANSACTION_PENDING],
            )
            transaction_id = cur.lastrowid
            cur.execute("INSERT INTO SALE (Transaction_ID) VALUES (%s)", [transaction_id])
        cur.execute("SELECT Price FROM PRODUCT WHERE Product_ID = %s", [product_id])
        price = cur.fetchone()[0]
        cur.execute(
            "SELECT COALESCE(MAX(Line_No), 0) + 1 FROM TRANSACTION_ITEM WHERE Transaction_ID = %s",
            [transaction_id],
        )
        line_no = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO TRANSACTION_ITEM "
            "(Line_No, Transaction_ID, Product_ID, Transaction_Quantity, Item_Direction, Unit_Price) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            [line_no, transaction_id, product_id, quantity, constants.ITEM_DIRECTION_OUT, price],
        )
        recalculate_transaction_total(transaction_id)
        return transaction_id


def view_cart(customer_id):
    with connection.cursor() as cur:
        transaction_id = _pending_sale(cur, customer_id)
        if transaction_id is None:
            return {"transaction_id": None, "items": [], "total": 0}
        cur.execute(
            "SELECT ti.*, p.Product_Name, p.Image_URL "
            "FROM TRANSACTION_ITEM ti JOIN PRODUCT p USING (Product_ID) "
            "WHERE ti.Transaction_ID = %s",
            [transaction_id],
        )
        items = _rows(cur)
        cur.execute(
            "SELECT Total_Amount FROM STORE_TRANSACTION WHERE Transaction_ID = %s",
            [transaction_id],
        )
        total = cur.fetchone()[0]
        return {"transaction_id": transaction_id, "items": items, "total": total}


def remove_item_from_cart(transaction_id, line_no):
    with connection.cursor() as cur:
        cur.execute(
            "DELETE FROM TRANSACTION_ITEM WHERE Transaction_ID = %s AND Line_No = %s",
            [transaction_id, line_no],
        )
    recalculate_transaction_total(transaction_id)


def view_order_history(customer_id):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM STORE_TRANSACTION WHERE Customer_ID = %s ORDER BY Transaction_Date DESC",
            [customer_id],
        )
        return _rows(cur)


# sales processing

def create_in_store_sale(customer_id, employee_id, items):
    # items = [{product_id, quantity, unit_price?}, ...]
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "INSERT INTO STORE_TRANSACTION (Customer_ID, Employee_ID, Status) VALUES (%s, %s, %s)",
            [customer_id, employee_id, constants.TRANSACTION_PENDING],
        )
        transaction_id = cur.lastrowid
        cur.execute("INSERT INTO SALE (Transaction_ID) VALUES (%s)", [transaction_id])
        for i, item in enumerate(items, start=1):
            unit_price = item.get("unit_price")
            if unit_price is None:
                cur.execute("SELECT Price FROM PRODUCT WHERE Product_ID = %s", [item["product_id"]])
                unit_price = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO TRANSACTION_ITEM "
                "(Line_No, Transaction_ID, Product_ID, Transaction_Quantity, Item_Direction, Unit_Price) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                [i, transaction_id, item["product_id"], item["quantity"],
                 constants.ITEM_DIRECTION_OUT, unit_price],
            )
        recalculate_transaction_total(transaction_id)
        return transaction_id


def complete_sale(transaction_id, employee_id, receipt_no):
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "SELECT Total_Amount FROM STORE_TRANSACTION WHERE Transaction_ID = %s",
            [transaction_id],
        )
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT COALESCE(SUM(Amount_Paid), 0) FROM PAYMENT WHERE Transaction_ID = %s",
            [transaction_id],
        )
        if cur.fetchone()[0] < total:
            raise ValueError("payments do not cover total")
        cur.execute(
            "SELECT Item_ID, Product_ID, Transaction_Quantity FROM TRANSACTION_ITEM "
            "WHERE Transaction_ID = %s AND Item_Direction = %s",
            [transaction_id, constants.ITEM_DIRECTION_OUT],
        )
        for item_id, product_id, qty in cur.fetchall():
            update_inventory(product_id, employee_id, -qty, item_id)
        cur.execute(
            "UPDATE STORE_TRANSACTION SET Status = %s, Employee_ID = %s, Receipt_No = %s "
            "WHERE Transaction_ID = %s",
            [constants.TRANSACTION_COMPLETED, employee_id, receipt_no, transaction_id],
        )
        return receipt_no


def void_transaction(transaction_id):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE STORE_TRANSACTION SET Status = %s "
            "WHERE Transaction_ID = %s AND Status = %s",
            [constants.TRANSACTION_VOIDED, transaction_id, constants.TRANSACTION_PENDING],
        )


def view_receipt(receipt_no):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM STORE_TRANSACTION WHERE Receipt_No = %s", [receipt_no]
        )
        txn = _one(cur)
        if txn is None:
            return None
        cur.execute(
            "SELECT * FROM TRANSACTION_ITEM WHERE Transaction_ID = %s",
            [txn["Transaction_ID"]],
        )
        items = _rows(cur)
        cur.execute(
            "SELECT * FROM PAYMENT WHERE Transaction_ID = %s",
            [txn["Transaction_ID"]],
        )
        payments = _rows(cur)
        return {"transaction": txn, "items": items, "payments": payments}


# trade-ins

def create_trade(customer_id, employee_id, offer_amount, cards):
    # cards = [{product_id, quantity, unit_price, direction}, ...]
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "INSERT INTO STORE_TRANSACTION (Customer_ID, Employee_ID, Status) VALUES (%s, %s, %s)",
            [customer_id, employee_id, constants.TRANSACTION_PENDING],
        )
        transaction_id = cur.lastrowid
        cur.execute(
            "INSERT INTO TRADE (Transaction_ID, Offer_Amount, Approval_Status) VALUES (%s, %s, %s)",
            [transaction_id, offer_amount, constants.TRADE_PENDING],
        )
        for i, card in enumerate(cards, start=1):
            cur.execute(
                "INSERT INTO TRANSACTION_ITEM "
                "(Line_No, Transaction_ID, Product_ID, Transaction_Quantity, Item_Direction, Unit_Price) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                [i, transaction_id, card["product_id"], card["quantity"],
                 card["direction"], card["unit_price"]],
            )
        return transaction_id


def calculate_trade_valuation(transaction_id, rule_ids, notes):
    with transaction.atomic(), connection.cursor() as cur:
        # sum market value of cards coming IN
        cur.execute(
            "SELECT ti.Product_ID, ti.Transaction_Quantity, sc.Variant_ID "
            "FROM TRANSACTION_ITEM ti "
            "JOIN SINGLE_CARD sc ON sc.Product_ID = ti.Product_ID "
            "WHERE ti.Transaction_ID = %s AND ti.Item_Direction = %s",
            [transaction_id, constants.ITEM_DIRECTION_IN],
        )
        market_total = 0
        for product_id, qty, variant_id in cur.fetchall():
            cur.execute(
                "SELECT Market_Value FROM CARD_MARKET_PRICE WHERE Variant_ID = %s "
                "ORDER BY Last_Updated DESC LIMIT 1",
                [variant_id],
            )
            row = cur.fetchone()
            market_total += (row[0] if row else 0) * qty

        # fold in whatever rules they picked
        supply_m = 1
        demand_m = 1
        margin = 0
        for rule_id in rule_ids:
            cur.execute(
                "SELECT Supply_Multiplier, Demand_Multiplier, Base_Margin "
                "FROM VALUATION_RULES WHERE Rule_ID = %s",
                [rule_id],
            )
            row = cur.fetchone()
            if row:
                supply_m *= float(row[0])
                demand_m *= float(row[1])
                margin = max(margin, float(row[2]))

        offer = market_total * supply_m * demand_m * (1 - margin)

        cur.execute(
            "INSERT INTO TRADE_VALUATION (Transaction_ID, Valuation_Notes) VALUES (%s, %s)",
            [transaction_id, notes],
        )
        valuation_id = cur.lastrowid
        for rule_id in rule_ids:
            cur.execute(
                "INSERT INTO VAL_RULES_APPLICATION (Valuation_ID, Rule_ID) VALUES (%s, %s)",
                [valuation_id, rule_id],
            )
        cur.execute(
            "UPDATE TRADE SET Offer_Amount = %s WHERE Transaction_ID = %s",
            [offer, transaction_id],
        )
        return offer


def approve_trade(transaction_id, approver_id):
    with connection.cursor() as cur:
        cur.execute("SELECT Approval_Limit FROM EMPLOYEE WHERE User_ID = %s", [approver_id])
        row = cur.fetchone()
        if not row:
            raise ValueError("approver not found")
        limit = row[0]

        cur.execute("SELECT Offer_Amount FROM TRADE WHERE Transaction_ID = %s", [transaction_id])
        offer = cur.fetchone()[0]

        # under their limit -> approve, otherwise leave pending for a manager
        if offer <= limit:
            cur.execute(
                "UPDATE TRADE SET Approver_ID = %s, Approval_Status = %s WHERE Transaction_ID = %s",
                [approver_id, constants.TRADE_APPROVED, transaction_id],
            )
            return constants.TRADE_APPROVED
        return constants.TRADE_PENDING


def reject_trade(transaction_id, approver_id):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE TRADE SET Approver_ID = %s, Approval_Status = %s WHERE Transaction_ID = %s",
            [approver_id, constants.TRADE_REJECTED, transaction_id],
        )


def view_pending_trades():
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM TRADE WHERE Approval_Status = %s", [constants.TRADE_PENDING]
        )
        return _rows(cur)


def complete_trade(transaction_id, employee_id, payments, receipt_no):
    # payments = [{payment_type, amount_paid}, ...]
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "SELECT t.Approval_Status, st.Customer_ID FROM TRADE t "
            "JOIN STORE_TRANSACTION st ON st.Transaction_ID = t.Transaction_ID "
            "WHERE t.Transaction_ID = %s",
            [transaction_id],
        )
        row = cur.fetchone()
        if row is None or row[0] != constants.TRADE_APPROVED:
            raise ValueError("trade must be approved")
        customer_id = row[1]
        for p in payments:
            record_payment(transaction_id, p["payment_type"], p["amount_paid"], customer_id)
        cur.execute(
            "SELECT Item_ID, Product_ID, Transaction_Quantity, Item_Direction "
            "FROM TRANSACTION_ITEM WHERE Transaction_ID = %s",
            [transaction_id],
        )
        for item_id, product_id, qty, direction in cur.fetchall():
            change = qty if direction == constants.ITEM_DIRECTION_IN else -qty
            update_inventory(product_id, employee_id, change, item_id)
        cur.execute(
            "UPDATE STORE_TRANSACTION SET Status = %s, Receipt_No = %s WHERE Transaction_ID = %s",
            [constants.TRANSACTION_COMPLETED, receipt_no, transaction_id],
        )
        return receipt_no


# returns

def look_up_sale_by_receipt(receipt_no):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM STORE_TRANSACTION WHERE Receipt_No = %s", [receipt_no]
        )
        txn = _one(cur)
        if txn is None:
            return None
        cur.execute(
            "SELECT * FROM TRANSACTION_ITEM WHERE Transaction_ID = %s",
            [txn["Transaction_ID"]],
        )
        items = _rows(cur)
        cur.execute(
            "SELECT 1 FROM TRANSACTION_RETURN WHERE Sale_ID = %s",
            [txn["Transaction_ID"]],
        )
        already_returned = cur.fetchone() is not None
        return {"transaction": txn, "items": items, "already_returned": already_returned}


def process_return(sale_id, employee_id, reason, returned_items):
    # returned_items = [{product_id, quantity, unit_price}, ...]
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute("SELECT 1 FROM TRANSACTION_RETURN WHERE Sale_ID = %s", [sale_id])
        if cur.fetchone():
            raise ValueError("sale already returned")
        cur.execute("SELECT Customer_ID FROM STORE_TRANSACTION WHERE Transaction_ID = %s", [sale_id])
        customer_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO STORE_TRANSACTION (Customer_ID, Employee_ID, Status) VALUES (%s, %s, %s)",
            [customer_id, employee_id, constants.TRANSACTION_COMPLETED],
        )
        transaction_id = cur.lastrowid
        cur.execute(
            "INSERT INTO TRANSACTION_RETURN (Transaction_ID, Sale_ID, Reason) VALUES (%s, %s, %s)",
            [transaction_id, sale_id, reason],
        )
        for i, item in enumerate(returned_items, start=1):
            cur.execute(
                "INSERT INTO TRANSACTION_ITEM "
                "(Line_No, Transaction_ID, Product_ID, Transaction_Quantity, Item_Direction, Unit_Price) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                [i, transaction_id, item["product_id"], item["quantity"],
                 constants.ITEM_DIRECTION_IN, item["unit_price"]],
            )
            cur.execute(
                "SELECT Item_ID FROM TRANSACTION_ITEM "
                "WHERE Transaction_ID = %s AND Line_No = %s",
                [transaction_id, i],
            )
            item_id = cur.fetchone()[0]
            update_inventory(item["product_id"], employee_id, item["quantity"], item_id)
        receipt_no = f"RET-{transaction_id}"
        cur.execute(
            "UPDATE STORE_TRANSACTION SET Receipt_No = %s WHERE Transaction_ID = %s",
            [receipt_no, transaction_id],
        )
        return receipt_no


# inventory management

def view_inventory():
    with connection.cursor() as cur:
        cur.execute("SELECT Product_Name, Quantity FROM PRODUCT ORDER BY Quantity")
        return _rows(cur)


def restock_product(product_id, user_id, quantity_added):
    return update_inventory(product_id, user_id, quantity_added, item_id=None)


def view_inventory_history(product_id):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM INVENTORY_UPDATE WHERE Product_ID = %s ORDER BY Update_Time DESC",
            [product_id],
        )
        return _rows(cur)


# card catalog and pricing

def add_card_set(set_code, set_name, game):
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO CARD_SET (Set_Code, Set_Name, Game) VALUES (%s, %s, %s)",
            [set_code, set_name, game],
        )


def add_card_and_variant(set_code, card_name, collector_number, rarity, external_id,
                         finish, language, market_value, market_high, market_low, source):
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO CARD (Set_Code, Card_Name, Collector_Number, Rarity, External_ID) "
            "VALUES (%s, %s, %s, %s, %s)",
            [set_code, card_name, collector_number, rarity, external_id],
        )
        card_id = cur.lastrowid
        cur.execute(
            "INSERT INTO CARD_VARIANT (Card_ID, Finish, Language) VALUES (%s, %s, %s)",
            [card_id, finish, language],
        )
        variant_id = cur.lastrowid
        cur.execute(
            "INSERT INTO CARD_MARKET_PRICE "
            "(Variant_ID, Market_Value, Market_High, Market_Low, Source) "
            "VALUES (%s, %s, %s, %s, %s)",
            [variant_id, market_value, market_high, market_low, source],
        )
        return {"card_id": card_id, "variant_id": variant_id}


def update_market_price(variant_id, market_value, market_high, market_low):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE CARD_MARKET_PRICE SET Market_Value = %s, Market_High = %s, Market_Low = %s, "
            "Last_Updated = NOW() WHERE Variant_ID = %s",
            [market_value, market_high, market_low, variant_id],
        )


def search_cards(card_name):
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM CARD JOIN CARD_SET USING (Set_Code) WHERE Card_Name LIKE %s",
            [f"%{card_name}%"],
        )
        return _rows(cur)


# valuation rules

def view_valuation_rules():
    with connection.cursor() as cur:
        cur.execute("SELECT * FROM VALUATION_RULES")
        return _rows(cur)


def add_valuation_rule(manager_id, supply_multiplier, demand_multiplier, base_margin):
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO VALUATION_RULES "
            "(User_ID, Supply_Multiplier, Demand_Multiplier, Base_Margin) "
            "VALUES (%s, %s, %s, %s)",
            [manager_id, supply_multiplier, demand_multiplier, base_margin],
        )
        return cur.lastrowid


def edit_valuation_rule(rule_id, supply_multiplier, demand_multiplier, base_margin):
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE VALUATION_RULES SET Supply_Multiplier = %s, Demand_Multiplier = %s, "
            "Base_Margin = %s WHERE Rule_ID = %s",
            [supply_multiplier, demand_multiplier, base_margin, rule_id],
        )
