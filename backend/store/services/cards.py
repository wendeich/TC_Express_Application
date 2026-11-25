from django.db import connection, transaction
from store import tcgdex
import store.constants as constants

def import_card(external_id):
    """ Imports cards from TCGdex API onto the local database """
    """ documentation: https://docs.djangoproject.com/en/6.1/topics/db/sql/ """
    data = tcgdex.get_card(external_id)
    card_set, card = data["card_set"], data["card"]

    with transaction.atomic(), connection.cursor() as cursor:
        # select and insert card set
        cursor.execute(
            "SELECT Set_Code FROM CARD_SET WHERE Set_Code = %s",
            [card_set["set_code"]],
        )
        set_created = cursor.fetchone() is None
        if set_created:
            cursor.execute(
                "INSERT INTO CARD_SET (Set_Code, Set_Name, Game) VALUES (%s, %s, %s)",
                [card_set["set_code"], card_set["set_name"], card_set["game"]],
            )

        # select and insert card
        cursor.execute(
            "SELECT Card_ID FROM CARD WHERE External_ID = %s",
            [card["external_id"]],
        )
        row = cursor.fetchone()
        card_created = row is None
        if card_created:
            cursor.execute(
                "INSERT INTO CARD (Set_Code, Card_Name, Collector_Number, Rarity, External_ID) VALUES (%s, %s, %s, %s, %s)",
                [card_set["set_code"], card["card_name"], card["collector_number"], card["rarity"], card["external_id"]]
            )
            card_id = cursor.lastrowid
        else: # card already exists, update it
            card_id = row[0]

        # insert variants and their pricing data
        variants = []
        for var in data["variants"]:
            cursor.execute(
                "SELECT Variant_ID FROM CARD_VARIANT WHERE Card_ID = %s AND Finish = %s AND Language = '%s'",
                [card_id, var["finish"], constants.DEFAULT_LANGUAGE]
            )
            row = cursor.fetchone()
            if row is None:
                cursor.execute(
                    "INSERT INTO CARD_VARIANT (Card_ID, Finish, Language) VALUES (%s, %s, '%s')",
                    [card_id, var["finish"], constants.DEFAULT_LANGUAGE]
                )
                variant_id = cursor.lastrowid
            else: # variant already exists, update it
                variant_id = row[0]

            price = var["market_value"] is not None
            if price:
                cursor.execute(
                    "INSERT INTO CARD_MARKET_PRICE (Variant_ID, Market_Value, Market_Low, Market_High, Source) VALUES (%s, %s, %s, %s, %s)",
                    [variant_id, var["market_value"], var["market_low"], var["market_high"], constants.PRICE_SOURCE_TCGDEX]
                )
                
            variants.append({"variant_id": variant_id, "finish": var["finish"], "market_value": var["market_value"], "price_saved": price})

    return {
        "card_id": card_id,
        "external_id": card["external_id"], 
        "card_name": card["card_name"], 
        "set_code": card_set["set_code"], 
        "set_created": set_created, 
        "card_created": card_created, 
        "image_url": data["image_url"], 
        "variants": variants
        }
           