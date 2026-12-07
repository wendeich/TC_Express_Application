from django.db import connection, transaction
# decimal matches our DB Values ex; DECIMAL(10, 2)
from decimal import Decimal, InvalidOperation
import store.constants as constants
from store import tcgdex

class ProductError(ValueError):
    """ Bad product data was provided """

class VariantNotFoundError(LookupError):
    """ CARD_VARIANT not found in database """

def add_card_as_product(variant_id, price, grading_company=None, grade=None, image_url=None):
    """ Adds a SINGLE_CARD PRODUCT to the database """
    try:
        price = Decimal(str(price)).quantize(constants.CENTS)  # rounds to 2 decimal places as in schema
    except (TypeError, ValueError, InvalidOperation):
        raise ProductError(f"Product must be a numerical value, got {price}")
    if not price.is_finite() or price < 0:
        raise ProductError(f"Product price cannot be negative or NaN, got {price}")

    grading_company = grading_company.strip().upper() if grading_company else None
    if (grading_company is None) != (grade is None):
        raise ProductError("Both grading_company and grade must be provided")
    if grading_company and grading_company not in constants.GRADING_COMPANIES:
        raise ProductError(f"grading_company must be one of {', '.join(constants.GRADING_COMPANIES)}, got {grading_company}")
    if grade is not None:
        try:
            grade = Decimal(str(grade)).quantize(constants.GRADE_PRECISION)  # rounds to 1 decimal place as in schema
        except (TypeError, ValueError, InvalidOperation):
            raise ProductError(f"Grade must be a numerical value, got {grade}")
        if not grade.is_finite() or not (constants.GRADE_MIN <= grade <= constants.GRADE_MAX):
            raise ProductError(f"Grade must be between {constants.GRADE_MIN} and {constants.GRADE_MAX}, got {grade}")

    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(
            # looks up card in database
            "SELECT c.Card_Name, s.Set_Name, c.Collector_Number, v.Finish, c.External_ID "
            "FROM CARD_VARIANT v JOIN CARD c ON c.Card_ID = v.Card_ID "
            "JOIN CARD_SET s ON s.Set_Code = c.Set_Code WHERE v.Variant_ID = %s",
            [variant_id]
        )
        row = cursor.fetchone()
        if row is None:
            raise VariantNotFoundError(f"Variant_ID {variant_id} not found in database")
        
        card_name, set_name, collector_number, finish, external_id = row
        # naming example "Charizard - Base Set #4 (Holofoil) PSA 10"
        product_name = f"{card_name} - {set_name} #{collector_number} ({finish})"
        if grading_company and grade:
            # adds grading company and grade to product name, stripping trailing zeros and decimals
            product_name += f" {grading_company} {str(grade).rstrip('0').rstrip('.')}" 

        if not image_url and external_id:
            # if no image_url provided, try to get it from TCGdex API
            try:
                image_url = tcgdex.get_card(external_id).get("image_url")
            except tcgdex.APIError:
                image_url = None

        cursor.execute(
            # insert into PRODUCT table, initial quanity set to 0
            "INSERT INTO PRODUCT (Product_Name, Price, Quantity, Image_URL) VALUES (%s, %s, 0, %s)",
            [product_name, price, image_url]
        )

        product_id = cursor.lastrowid
        
        cursor.execute(
            # insert into SINGLE_CARD table
            "INSERT INTO SINGLE_CARD (Product_ID, Variant_ID, Grading_Company, Grade) VALUES (%s, %s, %s, %s)",
            [product_id, variant_id, grading_company, grade]
        )
        
    return {
        "product_id": product_id,
        "product_name": product_name,
        "price": price,     
        "quantity": 0,
        "image_url": image_url
    }