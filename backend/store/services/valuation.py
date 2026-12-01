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

def _convert_to_str(value):
    """ Helper function to convert values to string after rounding to 2 decimal places """
    return str(value.quantize(CENTS))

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
    
    factor = rule_factor(margin, demand, supply)
    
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
        offer = (market_value * factor * quantity).quantize(CENTS, ROUND_HALF_UP)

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

    rule_label = f"Rule {rule_id}" if rule_id is not None else "Rule"
    rule_factor_formatted = format(factor.normalize(), 'f') #.normalize() to remove trailing zeros
    notes = [
        f"{rule_label}: Margin={margin}, Demand={demand}, Supply={supply}",
        f"Rule Factor: (1-{margin}) * {demand} * {supply} = {rule_factor_formatted}",
    ]

    for offer in individual_offers:
        notes.append(
            f"{offer['product_name']}, quantity x{offer['quantity']}: "
            f"{_convert_to_str(offer['market_value'])} * {rule_factor_formatted} * {offer['quantity']} = {_convert_to_str(offer['trade_offer'])}"
        )
    
    notes.append(f"Subtotal: {_convert_to_str(subtotal)}")
    notes.append(f"Bundle Factor: {bundle} for {total_cards} cards")
    notes.append(f"Final Offer: {_convert_to_str(final_offer)}")
    valuation_notes = "\n".join(notes)

    return {
        "offer": final_offer,
        "rule_factor": factor,
        "bundle_factor": bundle,
        "total_cards": total_cards,
        "individual_offers": individual_offers,
        "notes": valuation_notes
    }

def rule_factor(margin, demand, supply):
    """ formula: (1 - base_margin) * demand_multiplier * supply_multiplier """
    return (1 - margin) * demand * supply