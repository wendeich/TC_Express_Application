from decimal import InvalidOperation, Decimal, ROUND_HALF_UP
from store.constants import CENTS 

def _convert_to_decimal(value):
    """ Helper function to convert values to Decimal """
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Value must be a number, got {value}") 
    if not dec.is_finite() or dec < 0:
        raise ValueError(f"Value must be a non-negative number or not NaN, got {value}")
    
    return dec

def bundle_factor(total_cards_in_bundle):
    """ See README for explanation of bundle factor """
    if total_cards_in_bundle <= 4:
        return Decimal("1.00")
    if total_cards_in_bundle <= 9:
        return Decimal("0.95")
    if total_cards_in_bundle <= 24:
        return Decimal("0.90")
    
    return Decimal("0.85")

def calculate_trade_valuation(items, rule, rule_id=None):
    """ Calculates trade valuation based on Market_Price x (1-Margin) x Demand_Multiplier x Supply_Multiplier per card """
    if not items:
        raise ValueError("Trade needs items")

    margin = _convert_to_decimal(rule["margin"])
    demand = _convert_to_decimal(rule["demand"])
    supply = _convert_to_decimal(rule["supply"])

    if not (0 <= margin < 1):
        raise ValueError(f"Margin must be between 0 and 1, got {margin}")
    if demand <= 0 or supply <= 0:
        raise ValueError(f"Demand and Supply must be positive numbers, got demand={demand}, supply={supply}")
    
    rule_factor = (1 - margin) * demand * supply
    
    individual_offers = []
    total_cards = 0
    subtotal = Decimal("0")
    for item in items:
        product_name = item["product_name"]
        
        # Market_Value
        if item.get("market_value") is None:
            raise ValueError(f"Product '{product_name}' has no market value. Please import it first.")
        market_value = _convert_to_decimal(item["market_value"])
        
        if market_value <= 0:
            raise ValueError(f"Product '{product_name}' has a negative or no market value, please check the data: {market_value}")

        # Quantity
        quantity = item.get("quantity", 1) # defaults 1 if not given
        if not isinstance(quantity, int) or quantity < 1 or isinstance(quantity, bool):
            raise ValueError(f"Product '{product_name}' has invalid quantity: {quantity}; must be a positive integer of at least 1")

        # trade offer calculation formula from README, rounded up
        offer = (market_value * rule_factor * quantity).quantize(CENTS, ROUND_HALF_UP)

        individual_offers.append({
            "product_name": product_name,
            "market_value": market_value,
            "quantity": quantity,
            "trade_offer": offer,
        })

        # Bundling
        subtotal += offer
        total_cards += quantity

    # apply bundle factor if applicable
    bundle = bundle_factor(total_cards)
    final_offer = (subtotal * bundle).quantize(CENTS, ROUND_HALF_UP)

    #TODO TRADE_VALUATION.Valuation_Notes

    return {
        "offer": final_offer,
        "rule_factor": rule_factor,
        "bundle_factor": bundle,
        "total_cards": total_cards,
        "individual_offers": individual_offers,
    }