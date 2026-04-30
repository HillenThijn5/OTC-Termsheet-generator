# docgen/dropdowns_static.py

CURRENCIES = ["EUR", "USD", "GBP"]



COUNTERPARTY_A = [
    "Van Lanschot Kempen N.V.",
    "UBS AG",
    "ING Bank N.V.",
    "BNP Paribas",
    "Banco Santander S.A.",
    "Morgan Stanley Europe SE",
    "Banco Bilbao Vizcaya Argentaria, S.A.",
    "Société Générale",
    "Danske Bank A/S",
    "Goldman Sachs Bank Europe SE",
    "UniCredit Bank GmbH",
    "Citigroup Global Markets Europe AG",
    "BofA Securities Europe SA",
    "J.P. Morgan SE",
    "KBC Bank NV",
    "Leonteq Securities AG",
]

COUNTERPARTY_B = [
    "Van Lanschot Kempen N.V.",
    "UBS AG",
    "ING Bank N.V.",
    "BNP Paribas",
    "Banco Santander S.A.",
    "Morgan Stanley Europe SE",
    "Banco Bilbao Vizcaya Argentaria S.A.",
    "Société Générale",
    "Danske Bank A/S",
    "Goldman Sachs Bank Europe SE",
    "UniCredit Bank GmbH",
    "Citigroup Global Markets Europe AG",
    "BofA Securities Europe SA",
    "J.P. Morgan SE",
    "KBC Bank NV",
    "Leonteq Securities AG",
]


MEMORY_OPTIONS = ["Yes", "No"]

_BASKET_TYPE_MAP = {
    "worstof": ("Worst Performer", "WO"),
    "bestof": ("Best Performer", "BO"),
    "average": ("Average", "AVG"),
}

MATURITY = ["1Y", "2Y", "3Y", "4Y", "5Y", "6Y", "7Y"]


FLOATING_RATES = [
    "3M EURIBOR",
    "6M EURIBOR",
    "SONIA",
    "SOFR",
]


COUPON_PERIODS = [
    ["p.a.", 12],
    ["semi-annually", 6],
    ["quarterly", 3],
    ["monthly", 1],
]

PAYMENT_PERIODS = [p[0] for p in COUPON_PERIODS]
# Allowed payment periods per floating rate
RATE_PAYMENT_PERIODS = {
    "3M EURIBOR": ["quarterly"],
    "6M EURIBOR": ["semi-annually"],
    "SOFR": ["monthly", "quarterly", "semi-annually"],
    "SONIA": ["monthly", "quarterly", "semi-annually"],
}