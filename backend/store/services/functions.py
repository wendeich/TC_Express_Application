# all the db functions from our function specs
from django.db import connection, transaction
from store.services import valuation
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
    # locks on row until transaction committed
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute("SELECT Quantity FROM PRODUCT WHERE Product_ID = %s FOR UPDATE", [product_id])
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

def _get_rule(cur, rule_ids):
    """ Helper to get one valuation rule for the trade. Else it gets the latest rule. """
    rule_ids = rule_ids or []
    if len(rule_ids) > 1:
        raise ValueError("only one valuation rule can be applied to a trade")
    
    if rule_ids:
        cur.execute(
            "SELECT Rule_ID, Base_Margin, Demand_Multiplier, Supply_Multiplier "
            "FROM VALUATION_RULES WHERE Rule_ID = %s",
            [rule_ids[0]],
        )

    else:
        cur.execute(
            "SELECT Rule_ID, Base_Margin, Demand_Multiplier, Supply_Multiplier "
            "FROM VALUATION_RULES ORDER BY Rule_ID DESC LIMIT 1"
        )
    row = cur.fetchone()
    
    if row is None:
        raise ValueError("valuation rule not found")

    return row[0], {"margin": row[1], "demand": row[2], "supply": row[3]}


def _trade_status(cur, transaction_id):
    cur.execute("SELECT Approval_Status FROM TRADE WHERE Transaction_ID = %s FOR UPDATE", [transaction_id])
    row = cur.fetchone()

    if row is None:
        raise ValueError("trade not found")

    return row[0]


def create_trade(customer_id, employee_id, offer_amount, cards):
    # cards = [{product_id, quantity, direction, unit_price?}, ...]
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
            cur.execute("SELECT Price FROM PRODUCT WHERE Product_ID = %s", [card["product_id"]])
            row = cur.fetchone()
            if row is None:
                raise ValueError(f"product {card['product_id']} not found")
            unit_price = card.get("unit_price")
            if unit_price is None:
                unit_price = row[0] if card["direction"] == constants.ITEM_DIRECTION_OUT else 0
            cur.execute(
                "INSERT INTO TRANSACTION_ITEM "
                "(Line_No, Transaction_ID, Product_ID, Transaction_Quantity, Item_Direction, Unit_Price) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                [i, transaction_id, card["product_id"], card["quantity"],
                 card["direction"], unit_price],
            )
        return transaction_id


def apply_trade_valuation(transaction_id, rule_ids=None, notes=None):
    # calculation logic in valuation.py
    with transaction.atomic(), connection.cursor() as cur:
        if _trade_status(cur, transaction_id) != constants.TRADE_PENDING:
            raise ValueError("only PENDING trades can be valued")
        rule_id, rule = _get_rule(cur, rule_ids)

        cur.execute(
            "SELECT ti.Item_ID, p.Product_Name, ti.Transaction_Quantity, sc.Product_ID, "
            "  (SELECT mp.Market_Value FROM CARD_MARKET_PRICE mp WHERE mp.Variant_ID = sc.Variant_ID "
            "   ORDER BY mp.Last_Updated DESC, mp.Price_ID DESC LIMIT 1) "
            "FROM TRANSACTION_ITEM ti "
            "JOIN PRODUCT p ON p.Product_ID = ti.Product_ID "
            "LEFT JOIN SINGLE_CARD sc ON sc.Product_ID = ti.Product_ID "
            "WHERE ti.Transaction_ID = %s AND ti.Item_Direction = %s ORDER BY ti.Line_No",
            [transaction_id, constants.ITEM_DIRECTION_IN],
        )

        # trading for single cards only; ensure single card
        items = []
        for item_id, name, qty, single_card_id, market_value in cur.fetchall():
            if single_card_id is None:
                raise ValueError(f"'{name}' is not a single card; only single cards can be traded in")
            items.append({"item_id": item_id, "product_name": name, "quantity": qty, "market_value": market_value})

        result = valuation.calculate_trade_valuation(items, rule, rule_id)
        offer = result["offer"]
        all_notes = result["notes"] + (f"\nEmployee notes: {notes}" if notes else "")

        for item in items:
            cur.execute("UPDATE TRANSACTION_ITEM SET Unit_Price = %s WHERE Item_ID = %s",
                        [item["market_value"], item["item_id"]])

        # stores valuation and links it to the given trade
        cur.execute("SELECT Valuation_ID FROM TRADE_VALUATION WHERE Transaction_ID = %s", [transaction_id])

        # if a valuation already exists for this trade, update it; otherwise insert a new one
        row = cur.fetchone()
        if row is None:
            cur.execute("INSERT INTO TRADE_VALUATION (Transaction_ID, Valuation_Notes) VALUES (%s, %s)",
                        [transaction_id, all_notes])
            valuation_id = cur.lastrowid
        else:
            valuation_id = row[0]
            cur.execute("UPDATE TRADE_VALUATION SET Valuation_Notes = %s WHERE Valuation_ID = %s",
                        [all_notes, valuation_id])
            cur.execute("DELETE FROM VAL_RULES_APPLICATION WHERE Valuation_ID = %s", [valuation_id])

        cur.execute("INSERT INTO VAL_RULES_APPLICATION (Valuation_ID, Rule_ID) VALUES (%s, %s)",
                    [valuation_id, rule_id])

        cur.execute("UPDATE TRADE SET Offer_Amount = %s WHERE Transaction_ID = %s", [offer, transaction_id])

        # update total transaction amount post trade valuation
        cur.execute(
            "SELECT COALESCE(SUM(Transaction_Quantity * Unit_Price), 0) FROM TRANSACTION_ITEM "
            "WHERE Transaction_ID = %s AND Item_Direction = %s",
            [transaction_id, constants.ITEM_DIRECTION_OUT],
        )
        total = cur.fetchone()[0] - offer
        cur.execute("UPDATE STORE_TRANSACTION SET Total_Amount = %s WHERE Transaction_ID = %s",
                    [total, transaction_id])

        return {"transaction_id": transaction_id, "valuation_id": valuation_id, "rule_id": rule_id,
                "offer": offer, "total_amount": total, "notes": all_notes,
                "individual_offers": result["individual_offers"]}


def approve_trade(transaction_id, approver_id):
    with transaction.atomic(), connection.cursor() as cur:
        if _trade_status(cur, transaction_id) != constants.TRADE_PENDING:
            raise ValueError("only PENDING trades can be approved")
        cur.execute("SELECT Approval_Limit FROM EMPLOYEE WHERE User_ID = %s", [approver_id])
        row = cur.fetchone()
        if not row:
            raise ValueError("approver not found")
        limit = row[0]
        cur.execute("SELECT 1 FROM MANAGER WHERE User_ID = %s", [approver_id])
        is_manager = cur.fetchone() is not None

        cur.execute("SELECT Offer_Amount FROM TRADE WHERE Transaction_ID = %s", [transaction_id])
        offer = cur.fetchone()[0]

        # under their limit -> approve, otherwise leave pending for a manager
        if is_manager or offer <= limit:
            cur.execute(
                "UPDATE TRADE SET Approver_ID = %s, Approval_Status = %s WHERE Transaction_ID = %s",
                [approver_id, constants.TRADE_APPROVED, transaction_id],
            )
            return constants.TRADE_APPROVED
        return constants.TRADE_PENDING


def reject_trade(transaction_id, approver_id):
    # with check for pending status.
    with transaction.atomic(), connection.cursor() as cur:
        if _trade_status(cur, transaction_id) != constants.TRADE_PENDING:
            raise ValueError("only PENDING trades can be rejected")
        cur.execute(
            "UPDATE TRADE SET Approver_ID = %s, Approval_Status = %s WHERE Transaction_ID = %s",
            [approver_id, constants.TRADE_REJECTED, transaction_id],
        )

        # when rejected, update status to voided
        cur.execute(
            "UPDATE STORE_TRANSACTION SET Status = %s WHERE Transaction_ID = %s",
            [constants.TRANSACTION_VOIDED, transaction_id],
        )


def view_pending_trades():
    with connection.cursor() as cur:
        cur.execute(
            "SELECT * FROM TRADE WHERE Approval_Status = %s", [constants.TRADE_PENDING]
        )
        return _rows(cur)


def complete_trade(transaction_id, employee_id, payments=None, receipt_no=None):
    # payments = [{payment_type, amount_paid}, ...]
    with transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "SELECT t.Approval_Status, st.Customer_ID, st.Total_Amount, st.Status FROM TRADE t "
            "JOIN STORE_TRANSACTION st ON st.Transaction_ID = t.Transaction_ID "
            "WHERE t.Transaction_ID = %s FOR UPDATE",
            [transaction_id],
        )

        # check trade status
        row = cur.fetchone()
        if row is None or row[0] != constants.TRADE_APPROVED:
            raise ValueError("trade must be approved")
        if row[3] != constants.TRANSACTION_PENDING:
            raise ValueError("trade is already completed or voided")
        customer_id, total = row[1], row[2]

        for p in payments or []:
            record_payment(transaction_id, p["payment_type"], p["amount_paid"], customer_id)
        if total > 0:
            # if value of trade is less than total value of items, check payments
            cur.execute("SELECT COALESCE(SUM(Amount_Paid), 0) FROM PAYMENT WHERE Transaction_ID = %s",
                        [transaction_id])
            if cur.fetchone()[0] < total:
                raise ValueError(f"payments do not cover the {total} the customer owes")
        elif total < 0:
            # if value of trade is more than value of items sold, give store credit
            cur.execute("UPDATE CUSTOMER SET Store_Credit = Store_Credit + %s WHERE User_ID = %s",
                        [-total, customer_id])

        cur.execute(
            "SELECT Item_ID, Product_ID, Transaction_Quantity, Item_Direction "
            "FROM TRANSACTION_ITEM WHERE Transaction_ID = %s",
            [transaction_id],
        )
        for item_id, product_id, qty, direction in cur.fetchall():
            change = qty if direction == constants.ITEM_DIRECTION_IN else -qty
            update_inventory(product_id, employee_id, change, item_id)

        receipt_no = receipt_no or f"R-{transaction_id:06d}"

        cur.execute(
            "UPDATE STORE_TRANSACTION SET Status = %s, Employee_ID = %s, Receipt_No = %s "
            "WHERE Transaction_ID = %s",
            [constants.TRANSACTION_COMPLETED, employee_id, receipt_no, transaction_id],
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
        cur.execute("SELECT Product_ID,Product_Name, Quantity FROM PRODUCT ORDER BY Quantity")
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
