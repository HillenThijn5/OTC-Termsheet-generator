
# docgen/data/ts_db.py
import pyodbc

CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=sql_structuredproducts.fvlprod.fvl;"
    "DATABASE=StructuredProducts2010;"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

def fetch_all_funds():
    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()

    cur.execute("""
        SELECT FundId, FundDescription, FundISIN, PriceTicker, FundType
        FROM dbo.Fund
        ORDER BY FundId
    """)

    rows = cur.fetchall()
    cur.close()
    conn.close()

    return rows
def fetch_all_baskets():
    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()

    cur.execute("""
        SELECT BasketId, BasketDescription, Type
        FROM dbo.Basket
        ORDER BY BasketId
    """)

    rows = cur.fetchall()
    cur.close()
    conn.close()

    return rows

def fetch_basket_funds(basket_id: int):
    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()
    cur.execute("""
    SELECT
        F.FundId,
        F.FundDescription,
        F.FundISIN,
        F.PriceTicker,
        F.FundType
    FROM dbo.BasketFunds BF
    JOIN dbo.Fund F
      ON F.FundId = BF.InstrumentIdentifier
     AND BF.InstrumentIdentifierType = 'FundId'
    WHERE BF.BasketId = ?
    ORDER BY F.FundId
    """, basket_id)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows



def fetch_holidays_for_product(
    fund_id: int | None = None,
    basket_id: int | None = None
) -> list[str]:
    """
    Returns a list of YYYY-MM-DD holiday strings applicable
    to either a single underlying (fund_id) or a basket (basket_id).

    - If fund_id is given: returns holidays for that fund
    - If basket_id is given: returns holidays for all funds in the basket
    """
    if fund_id is None and basket_id is None:
        return []

    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT DISTINCT
            CONVERT(date, H.HolidayDate) AS HolidayDate
        FROM dbo.Fund F
        JOIN dbo.FundingCurveMapping FCM
            ON F.Currency = FCM.CurrencyId
        JOIN dbo.FundingCurve FC
            ON FCM.FundingCurveId = FC.CurveId
        JOIN dbo.Rates R
            ON FC.RateId = R.RateId
        JOIN dbo.Calendars C
            ON R.CalenderId = C.CalendarId
        JOIN dbo.Holidays H
            ON H.CalendarId = C.CalendarId
        WHERE
            ( ? IS NOT NULL AND F.FundId = ? )
            OR
            ( ? IS NOT NULL AND F.FundId IN (
                SELECT BF.InstrumentIdentifier
                FROM dbo.BasketFunds BF
                WHERE BF.BasketId = ?
                  AND BF.InstrumentIdentifierType = 'FundId'
            ))
        ORDER BY HolidayDate
        """,
        fund_id, fund_id, basket_id, basket_id
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [str(r[0]) for r in rows]
