import json
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from tcgdexsdk import Language, TCGdex

tcgdex = TCGdex() # Initialize with default language (English)

# Initialize with language as string
tcgdex = TCGdex("en")# Async usage

# Sync usage
card = tcgdex.card.getSync("swsh3-136")
