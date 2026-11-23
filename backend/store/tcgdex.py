import requests
from urllib.parse import quote

# constants
API_URL = "https://api.tcgdex.net/v2/en"
TIMEOUT = 10 # seconds

""" See https://tcgdex.dev/reference/card for flags and pricing keys"""
VARIANTS = [
    ("normal", "Normal", ["normal"]),
    ("reverse", "Reverse Holofoil", ["reverse-holofoil"]),
    ("holo", "Holofoil", ["holofoil"]),
    ("firstEdition", "1st Edition", ["1st-edition", "1st-edition-holofoil"]),
]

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
    for flag, finish, price_keys in VARIANTS:
        if not flags.get(flag):
            continue # card is not in any variants listed
        price = next((tcgplayer[key] for key in price_keys if isinstance(tcgplayer.get(key), dict)), None)
        variants.append({
            "finish": finish,
            "market_value": price.get("marketPrice") if price else None,
            "market_low": price.get("lowPrice") if price else None,
            "market_high": price.get("highPrice") if price else None,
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