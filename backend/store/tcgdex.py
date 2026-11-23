import requests
from urllib.parse import quote

# constants
API_URL = "https://api.tcgdex.net/v2/en"
TIMEOUT = 10 # seconds

""" See https://tcgdex.dev/reference/card for flags and pricing keys"""
""" TCGPlayer prices cards by finish, sometimes a card won't exist. Should get pricing data from 
    TCGPlayer first then if not found, get it from flag finishes of TCGdex. """
# TCGPlayer pricing keys per finish
PRICE_KEY_FINISH = {
    "normal": "Normal",
    "holofoil": "Holofoil",
    "reverse-holofoil": "Reverse Holofoil",
    "1st-edition": "1st Edition",
    "1st-edition-holofoil": "1st Edition Holofoil",
}

# TCGDex variant flags
FLAG_FINISH = {
    "normal": "Normal",
    "holo": "Holofoil",
    "reverse": "Reverse Holofoil",
    "firstEdition": "1st Edition"
}

s = requests.Session()
# default accepts json
s.headers.update({"Accept": "application/json"})

class APIError(Exception):
    """ Custom exception for TCGDex API errors """
    pass

class CardNotFoundError(APIError):
    """ Custom exception for card not found errors; no card with id """
    pass

def _get(path, params=None):
    """ Helper function for GET requests to TCGDex API """
    try:
        r = s.get(f"{API_URL}{path}", params=params, timeout=TIMEOUT)
    except requests.exceptions.RequestException as e: # requests raised exceptions
        raise APIError(f"Request failed: {e}")

    if r.status_code == 404:
        raise CardNotFoundError(path)
    if not r.ok:
        raise APIError(f"Request failed with {r.status_code}: {r.text}")
    return r.json()

def search_card(name, limit=50):
    """ GET request with API_URL/cards?name= """
    """ documentation: https://tcgdex.dev/rest/filtering-sorting-pagination"""
    results = _get("/cards", {
        "name": name,
        "pagination:page": 1,
        "pagination:itemsPerPage": limit,
    })
    return [
        {
            "external_id": card["id"],
            "name": card["name"],
            "collector_number": card["localId"],
            "image_url": f'{card["image"]}/low.webp' if card.get("image") else None,
        }
        for card in results
    ]

def get_card(card_id):
    """ GET request with API_URL/cards/{card_id} """
    """ documentation: https://tcgdex.dev/reference/card#pricing"""
    card = _get(f"/cards/{quote(card_id)}")
    flags = card.get("variants", {})
    tcgplayer = (card.get("pricing", {}).get("tcgplayer", {}))

    variants = []
    for key, price in tcgplayer.items():
        if not isinstance(price, dict):
            continue # skips if price not a dict 
        variants.append({
            "finish": PRICE_KEY_FINISH.get(key, key.replace("-", " ").title()),
            "market_value": price.get("marketPrice") if price else None,
            "market_low": price.get("lowPrice") if price else None,
            "market_high": price.get("highPrice") if price else None,
        })

    # nothing in TCGplayer found... defaults to TCGdex flags for finish with no market pricing data
    if not variants:
        for flag, finish in FLAG_FINISH.items():
            if flags.get(flag):
                variants.append({
                    "finish": finish,
                    "market_value": None,
                    "market_low": None,
                    "market_high": None,
                })

    set = card["set"]
    # returns card details; rarity and image are examples of data that can be null so we use .get() to avoid error
    return {
        "card_set": {"set_code": set["id"], "set_name": set["name"], "game": "Pokemon"},
        "card": {
            "card_name": card["name"],
            "collector_number": card["localId"],
            "rarity": card.get("rarity"),
            "external_id": card["id"],
        },
        "image_url": f'{card["image"]}/high.webp' if card.get("image") else None,
        "variants": variants,
        "price_source": "TCGDex",
        "price_currency": tcgplayer.get("unit"),
        "price_updated": tcgplayer.get("updated"),
    }