import pandas as pd
import numpy as np
import os
import time
import re
import ast
from sqlalchemy.sql import text
from datetime import datetime, timedelta
from typing import Dict, List, Union
from sqlalchemy import create_engine, Engine

from smolagents import tool, CodeAgent

import re

# ------------
# ZJ libraries
# ------------
from openai import OpenAI
# -------------------------

# Create an SQLite database
db_engine = create_engine("sqlite:///munder_difflin.db")

# List containing the different kinds of papers 
paper_supplies = [
    # Paper Types (priced per sheet unless specified)
    {"item_name": "A4 paper",                         "category": "paper",        "unit_price": 0.05},
    {"item_name": "Letter-sized paper",              "category": "paper",        "unit_price": 0.06},
    {"item_name": "Cardstock",                        "category": "paper",        "unit_price": 0.15},
    {"item_name": "Colored paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Glossy paper",                     "category": "paper",        "unit_price": 0.20},
    {"item_name": "Matte paper",                      "category": "paper",        "unit_price": 0.18},
    {"item_name": "Recycled paper",                   "category": "paper",        "unit_price": 0.08},
    {"item_name": "Eco-friendly paper",               "category": "paper",        "unit_price": 0.12},
    {"item_name": "Poster paper",                     "category": "paper",        "unit_price": 0.25},
    {"item_name": "Banner paper",                     "category": "paper",        "unit_price": 0.30},
    {"item_name": "Kraft paper",                      "category": "paper",        "unit_price": 0.10},
    {"item_name": "Construction paper",               "category": "paper",        "unit_price": 0.07},
    {"item_name": "Wrapping paper",                   "category": "paper",        "unit_price": 0.15},
    {"item_name": "Glitter paper",                    "category": "paper",        "unit_price": 0.22},
    {"item_name": "Decorative paper",                 "category": "paper",        "unit_price": 0.18},
    {"item_name": "Letterhead paper",                 "category": "paper",        "unit_price": 0.12},
    {"item_name": "Legal-size paper",                 "category": "paper",        "unit_price": 0.08},
    {"item_name": "Crepe paper",                      "category": "paper",        "unit_price": 0.05},
    {"item_name": "Photo paper",                      "category": "paper",        "unit_price": 0.25},
    {"item_name": "Uncoated paper",                   "category": "paper",        "unit_price": 0.06},
    {"item_name": "Butcher paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Heavyweight paper",                "category": "paper",        "unit_price": 0.20},
    {"item_name": "Standard copy paper",              "category": "paper",        "unit_price": 0.04},
    {"item_name": "Bright-colored paper",             "category": "paper",        "unit_price": 0.12},
    {"item_name": "Patterned paper",                  "category": "paper",        "unit_price": 0.15},

    # Product Types (priced per unit)
    {"item_name": "Paper plates",                     "category": "product",      "unit_price": 0.10},  # per plate
    {"item_name": "Paper cups",                       "category": "product",      "unit_price": 0.08},  # per cup
    {"item_name": "Paper napkins",                    "category": "product",      "unit_price": 0.02},  # per napkin
    {"item_name": "Disposable cups",                  "category": "product",      "unit_price": 0.10},  # per cup
    {"item_name": "Table covers",                     "category": "product",      "unit_price": 1.50},  # per cover
    {"item_name": "Envelopes",                        "category": "product",      "unit_price": 0.05},  # per envelope
    {"item_name": "Sticky notes",                     "category": "product",      "unit_price": 0.03},  # per sheet
    {"item_name": "Notepads",                         "category": "product",      "unit_price": 2.00},  # per pad
    {"item_name": "Invitation cards",                 "category": "product",      "unit_price": 0.50},  # per card
    {"item_name": "Flyers",                           "category": "product",      "unit_price": 0.15},  # per flyer
    {"item_name": "Party streamers",                  "category": "product",      "unit_price": 0.05},  # per roll
    {"item_name": "Decorative adhesive tape (washi tape)", "category": "product", "unit_price": 0.20},  # per roll
    {"item_name": "Paper party bags",                 "category": "product",      "unit_price": 0.25},  # per bag
    {"item_name": "Name tags with lanyards",          "category": "product",      "unit_price": 0.75},  # per tag
    {"item_name": "Presentation folders",             "category": "product",      "unit_price": 0.50},  # per folder

    # Large-format items (priced per unit)
    {"item_name": "Large poster paper (24x36 inches)", "category": "large_format", "unit_price": 1.00},
    {"item_name": "Rolls of banner paper (36-inch width)", "category": "large_format", "unit_price": 2.50},

    # Specialty papers
    {"item_name": "100 lb cover stock",               "category": "specialty",    "unit_price": 0.50},
    {"item_name": "80 lb text paper",                 "category": "specialty",    "unit_price": 0.40},
    {"item_name": "250 gsm cardstock",                "category": "specialty",    "unit_price": 0.30},
    {"item_name": "220 gsm poster paper",             "category": "specialty",    "unit_price": 0.35},
]

paper_supplies_lookup = {p["item_name"]: float(p["unit_price"]) for p in paper_supplies}

catalog_item_names = [p["item_name"] for p in paper_supplies]

catalog_item_aliases = {
    "A4 paper": ["a4 white paper", "a4 paper", "white a4 paper", "a4 white printer paper"],
    "Letter-sized paper": ["letter sized paper", "letter-sized paper", "letter paper"],
    "Cardstock": ["cardstock", "card stock", "cardboard", "card board"],
    "Colored paper": ["colored paper", "colour paper", "a3 colored paper", "a3 colour paper"],
    "Standard copy paper": ["standard printing paper", "standard copy paper", "printing paper", "copy paper"],
    "Kraft paper": ["kraft paper", "brown paper"],
    "Construction paper": ["construction paper", "craft paper"],
    "Paper cups": ["cups", "paper cup"],
    "Paper plates": ["plates", "paper plate"],
    "Paper napkins": ["napkins", "paper napkin"],
    "Table covers": ["table cover", "table covers"],
    "Envelopes": ["envelope", "envelopes"],
    "Sticky notes": ["sticky note", "sticky notes"],
    "Notepads": ["notepad", "notepads"],
    "Invitation cards": ["invitation card", "invitation cards"],
    "Flyers": ["flyer", "flyers"],
    "Party streamers": ["streamer", "streamers", "party streamers"],
    "Decorative adhesive tape (washi tape)": ["washi tape", "decorative adhesive tape", "adhesive tape"],
    "Paper party bags": ["paper party bag", "party bags", "paper bags"],
    "Name tags with lanyards": ["name tag", "name tags", "lanyards"],
    "Presentation folders": ["presentation folder", "presentation folders", "folders"],
    "Large poster paper (24x36 inches)": ["large poster paper", "24x36 poster paper"],
    "Rolls of banner paper (36-inch width)": ["banner paper", "rolls of banner paper"],
    "100 lb cover stock": ["cover stock", "100 lb cover stock"],
    "80 lb text paper": ["text paper", "80 lb text paper"],
    "250 gsm cardstock": ["250 gsm cardstock"],
    "220 gsm poster paper": ["220 gsm poster paper"],
}

# Given below are some utility functions you can use to implement your multi-agent system

def generate_sample_inventory(paper_supplies: list, coverage: float = 0.4, seed: int = 137) -> pd.DataFrame:
    """
    Generate inventory for exactly a specified percentage of items from the full paper supply list.

    This function randomly selects exactly `coverage` × N items from the `paper_supplies` list,
    and assigns each selected item:
    - a random stock quantity between 200 and 800,
    - a minimum stock level between 50 and 150.

    The random seed ensures reproducibility of selection and stock levels.

    Args:
        paper_supplies (list): A list of dictionaries, each representing a paper item with
                               keys 'item_name', 'category', and 'unit_price'.
        coverage (float, optional): Fraction of items to include in the inventory (default is 0.4, or 40%).
        seed (int, optional): Random seed for reproducibility (default is 137).

    Returns:
        pd.DataFrame: A DataFrame with the selected items and assigned inventory values, including:
                      - item_name
                      - category
                      - unit_price
                      - current_stock
                      - min_stock_level
    """
    # Ensure reproducible random output
    np.random.seed(seed)

    # Calculate number of items to include based on coverage
    num_items = int(len(paper_supplies) * coverage)

    # Randomly select item indices without replacement
    selected_indices = np.random.choice(
        range(len(paper_supplies)),
        size=num_items,
        replace=False
    )

    # Extract selected items from paper_supplies list
    selected_items = [paper_supplies[i] for i in selected_indices]

    # Construct inventory records
    inventory = []
    for item in selected_items:
        inventory.append({
            "item_name": item["item_name"],
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": np.random.randint(200, 800),  # Realistic stock range
            "min_stock_level": np.random.randint(50, 150)  # Reasonable threshold for reordering
        })

    # Return inventory as a pandas DataFrame
    return pd.DataFrame(inventory)

def init_database(db_engine: Engine, seed: int = 137) -> Engine:    
    """
    Set up the Munder Difflin database with all required tables and initial records.

    This function performs the following tasks:
    - Creates the 'transactions' table for logging stock orders and sales
    - Loads customer inquiries from 'quote_requests.csv' into a 'quote_requests' table
    - Loads previous quotes from 'quotes.csv' into a 'quotes' table, extracting useful metadata
    - Generates a random subset of paper inventory using `generate_sample_inventory`
    - Inserts initial financial records including available cash and starting stock levels

    Args:
        db_engine (Engine): A SQLAlchemy engine connected to the SQLite database.
        seed (int, optional): A random seed used to control reproducibility of inventory stock levels.
                              Default is 137.

    Returns:
        Engine: The same SQLAlchemy engine, after initializing all necessary tables and records.

    Raises:
        Exception: If an error occurs during setup, the exception is printed and raised.
    """
    try:
        # ----------------------------
        # 1. Create an empty 'transactions' table schema
        # ----------------------------
        transactions_schema = pd.DataFrame({
            "id": [],
            "item_name": [],
            "transaction_type": [],  # 'stock_orders' or 'sales'
            "units": [],             # Quantity involved
            "price": [],             # Total price for the transaction
            "transaction_date": [],  # ISO-formatted date
        })
        transactions_schema.to_sql("transactions", db_engine, if_exists="replace", index=False)

        # Set a consistent starting date
        initial_date = datetime(2025, 1, 1).isoformat()

        # ----------------------------
        # 2. Load and initialize 'quote_requests' table
        # ----------------------------
        quote_requests_df = pd.read_csv("quote_requests.csv")
        quote_requests_df["id"] = range(1, len(quote_requests_df) + 1)
        quote_requests_df.to_sql("quote_requests", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 3. Load and transform 'quotes' table
        # ----------------------------
        quotes_df = pd.read_csv("quotes.csv")
        quotes_df["request_id"] = range(1, len(quotes_df) + 1)
        quotes_df["order_date"] = initial_date

        # Unpack metadata fields (job_type, order_size, event_type) if present
        if "request_metadata" in quotes_df.columns:
            quotes_df["request_metadata"] = quotes_df["request_metadata"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) else x
            )
            quotes_df["job_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("job_type", ""))
            quotes_df["order_size"] = quotes_df["request_metadata"].apply(lambda x: x.get("order_size", ""))
            quotes_df["event_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("event_type", ""))

        # Retain only relevant columns
        quotes_df = quotes_df[[
            "request_id",
            "total_amount",
            "quote_explanation",
            "order_date",
            "job_type",
            "order_size",
            "event_type"
        ]]
        quotes_df.to_sql("quotes", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 4. Generate inventory and seed stock
        # ----------------------------
        inventory_df = generate_sample_inventory(paper_supplies, seed=seed)

        # Seed initial transactions
        initial_transactions = []

        # Add a starting cash balance via a dummy sales transaction
        initial_transactions.append({
            "item_name": None,
            "transaction_type": "sales",
            "units": None,
            "price": 50000.0,
            "transaction_date": initial_date,
        })

        # Add one stock order transaction per inventory item
        for _, item in inventory_df.iterrows():
            initial_transactions.append({
                "item_name": item["item_name"],
                "transaction_type": "stock_orders",
                "units": item["current_stock"],
                "price": item["current_stock"] * item["unit_price"],
                "transaction_date": initial_date,
            })

        # Commit transactions to database
        pd.DataFrame(initial_transactions).to_sql("transactions", db_engine, if_exists="append", index=False)

        # Save the inventory reference table
        inventory_df.to_sql("inventory", db_engine, if_exists="replace", index=False)

        return db_engine

    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def create_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: Union[str, datetime],
) -> int:
    """
    This function records a transaction of type 'stock_orders' or 'sales' with a specified
    item name, quantity, total price, and transaction date into the 'transactions' table of the database.

    Args:
        item_name (str): The name of the item involved in the transaction.
        transaction_type (str): Either 'stock_orders' or 'sales'.
        quantity (int): Number of units involved in the transaction.
        price (float): Total price of the transaction.
        date (str or datetime): Date of the transaction in ISO 8601 format.

    Returns:
        int: The ID of the newly inserted transaction.

    Raises:
        ValueError: If `transaction_type` is not 'stock_orders' or 'sales'.
        Exception: For other database or execution errors.
    """
    try:
        # Convert datetime to ISO string if necessary
        date_str = date.isoformat() if isinstance(date, datetime) else date

        # Validate transaction type
        if transaction_type not in {"stock_orders", "sales"}:
            raise ValueError("Transaction type must be 'stock_orders' or 'sales'")

        # Prepare transaction record as a single-row DataFrame
        transaction = pd.DataFrame([{
            "item_name": item_name,
            "transaction_type": transaction_type,
            "units": quantity,
            "price": price,
            "transaction_date": date_str,
        }])

        # Insert the record into the database
        transaction.to_sql("transactions", db_engine, if_exists="append", index=False)

        # Fetch and return the ID of the inserted row
        result = pd.read_sql("SELECT last_insert_rowid() as id", db_engine)
        return int(result.iloc[0]["id"])

    except Exception as e:
        print(f"Error creating transaction: {e}")
        raise

def get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Retrieve a snapshot of available inventory as of a specific date.

    This function calculates the net quantity of each item by summing 
    all stock orders and subtracting all sales up to and including the given date.

    Only items with positive stock are included in the result.

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    # SQL query to compute stock levels per item as of the given date
    query = """
        SELECT
            item_name,
            SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END) as stock
        FROM transactions
        WHERE item_name IS NOT NULL
        AND transaction_date <= :as_of_date
        GROUP BY item_name
        HAVING stock > 0
    """

    # Execute the query with the date parameter
    result = pd.read_sql(query, db_engine, params={"as_of_date": as_of_date})

    # Convert the result into a dictionary {item_name: stock}
    return dict(zip(result["item_name"], result["stock"]))

def get_stock_level(item_name: str, as_of_date: Union[str, datetime]) -> pd.DataFrame:
    """
    Retrieve the stock level of a specific item as of a given date.

    This function calculates the net stock by summing all 'stock_orders' and 
    subtracting all 'sales' transactions for the specified item up to the given date.

    Args:
        item_name (str): The name of the item to look up.
        as_of_date (str or datetime): The cutoff date (inclusive) for calculating stock.

    Returns:
        pd.DataFrame: A single-row DataFrame with columns 'item_name' and 'current_stock'.
    """
    # Convert date to ISO string format if it's a datetime object
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # SQL query to compute net stock level for the item (case-insensitive match)
    stock_query = """
        SELECT
            item_name,
            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END), 0) AS current_stock
        FROM transactions
        WHERE LOWER(item_name) = LOWER(:item_name)
        AND transaction_date <= :as_of_date
    """

    # Execute query and return result as a DataFrame
    return pd.read_sql(
        stock_query,
        db_engine,
        params={"item_name": item_name, "as_of_date": as_of_date},
    )

def get_supplier_delivery_date(input_date_str: str, quantity: int) -> str:
    """
    Estimate the supplier delivery date based on the requested order quantity and a starting date.

    Delivery lead time increases with order size:
        - ≤10 units: same day
        - 11–100 units: 1 day
        - 101–1000 units: 4 days
        - >1000 units: 7 days

    Args:
        input_date_str (str): The starting date in ISO format (YYYY-MM-DD).
        quantity (int): The number of units in the order.

    Returns:
        str: Estimated delivery date in ISO format (YYYY-MM-DD).
    """
    # Debug log (comment out in production if needed)
    print(f"        FUNC (get_supplier_delivery_date): Calculating for qty {quantity} from date string '{input_date_str}'")

    # Attempt to parse the input date
    try:
        input_date_dt = datetime.fromisoformat(input_date_str.split("T")[0])
    except (ValueError, TypeError):
        # Fallback to current date on format error
        print(f"WARN (get_supplier_delivery_date): Invalid date format '{input_date_str}', using today as base.")
        input_date_dt = datetime.now()

    # Determine delivery delay based on quantity
    if quantity <= 10:
        days = 0
    elif quantity <= 100:
        days = 1
    elif quantity <= 1000:
        days = 4
    else:
        days = 7

    # Add delivery days to the starting date
    delivery_date_dt = input_date_dt + timedelta(days=days)

    # Return formatted delivery date
    return delivery_date_dt.strftime("%Y-%m-%d")

def get_cash_balance(as_of_date: Union[str, datetime]) -> float:
    """
    Calculate the current cash balance as of a specified date.

    The balance is computed by subtracting total stock purchase costs ('stock_orders')
    from total revenue ('sales') recorded in the transactions table up to the given date.

    Args:
        as_of_date (str or datetime): The cutoff date (inclusive) in ISO format or as a datetime object.

    Returns:
        float: Net cash balance as of the given date. Returns 0.0 if no transactions exist or an error occurs.
    """
    try:
        # Convert date to ISO format if it's a datetime object
        if isinstance(as_of_date, datetime):
            as_of_date = as_of_date.isoformat()

        # Query all transactions on or before the specified date
        transactions = pd.read_sql(
            "SELECT * FROM transactions WHERE transaction_date <= :as_of_date",
            db_engine,
            params={"as_of_date": as_of_date},
        )

        # Compute the difference between sales and stock purchases
        if not transactions.empty:
            total_sales = transactions.loc[transactions["transaction_type"] == "sales", "price"].sum()
            total_purchases = transactions.loc[transactions["transaction_type"] == "stock_orders", "price"].sum()
            return float(total_sales - total_purchases)

        return 0.0

    except Exception as e:
        print(f"Error getting cash balance: {e}")
        return 0.0

def generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """
    # Normalize date input
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # Get current cash balance
    cash = get_cash_balance(as_of_date)

    # Get current inventory snapshot
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    inventory_value = 0.0
    inventory_summary = []

    # Compute total inventory value and summary by item
    for _, item in inventory_df.iterrows():
        stock_info = get_stock_level(item["item_name"], as_of_date)
        stock = stock_info["current_stock"].iloc[0]
        item_value = stock * item["unit_price"]
        inventory_value += item_value

        inventory_summary.append({
            "item_name": item["item_name"],
            "stock": stock,
            "unit_price": item["unit_price"],
            "value": item_value,
        })

    # Identify top-selling products by revenue
    top_sales_query = """
        SELECT item_name, SUM(units) as total_units, SUM(price) as total_revenue
        FROM transactions
        WHERE transaction_type = 'sales' AND transaction_date <= :date
        GROUP BY item_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """
    top_sales = pd.read_sql(top_sales_query, db_engine, params={"date": as_of_date})
    top_selling_products = top_sales.to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "cash_balance": cash,
        "inventory_value": inventory_value,
        "total_assets": cash + inventory_value,
        "inventory_summary": inventory_summary,
        "top_selling_products": top_selling_products,
    }

def search_quote_history(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - original_request
            - total_amount
            - quote_explanation
            - job_type
            - order_size
            - event_type
            - order_date
    """
    conditions = []
    params = {}

    # Build SQL WHERE clause using LIKE filters for each search term
    for i, term in enumerate(search_terms):
        param_name = f"term_{i}"
        conditions.append(
            f"(LOWER(qr.response) LIKE :{param_name} OR "
            f"LOWER(q.quote_explanation) LIKE :{param_name})"
        )
        params[param_name] = f"%{term.lower()}%"

    # Combine conditions; fallback to always-true if no terms provided
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # Final SQL query to join quotes with quote_requests
    query = f"""
        SELECT
            qr.response AS original_request,
            q.total_amount,
            q.quote_explanation,
            q.job_type,
            q.order_size,
            q.event_type,
            q.order_date
        FROM quotes q
        JOIN quote_requests qr ON q.request_id = qr.id
        WHERE {where_clause}
        ORDER BY q.order_date DESC
        LIMIT {limit}
    """

    # Execute parameterized query
    with db_engine.connect() as conn:
        result = conn.execute(text(query), params)
        return [dict(row._mapping) for row in result]

def calculate_discount(quantity):
    if quantity >= 2500:
        return 0.10
    elif quantity >= 1000:
        return 0.08
    elif quantity >= 500:
        return 0.05
    elif quantity >= 100:
        return 0.03
    else:
        return 0.0

def status_dot(can_fulfill: bool, needs_reorder: bool = False) -> str:
    return "🟠" if needs_reorder else ("🟢" if can_fulfill else "🟠")

def order_status_display(status: str) -> tuple[str, str]:
    if status == "completed":
        return "✅", "Order Status: completed"
    if status == "partial":
        return "🟡", "Order Status: partially satisfied"
    return "❌", "Order Status: rejected"

def supplier_delivery_exceeds_requested_date(supplier_date: str, requested_date: str) -> bool:
    """Return True when the supplier ETA is later than the customer's requested date."""
    if not supplier_date or not requested_date:
        return False

    supplier_dt = datetime.strptime(supplier_date, "%Y-%m-%d")
    requested_dt = datetime.strptime(requested_date, "%Y-%m-%d")
    return supplier_dt > requested_dt

def resolve_order_status(order_decision: dict, requested_delivery_date: str) -> str:
    """Return completed unless the supplier ETA is later than requested."""
    supplier_delivery_date = order_decision.get("estimated_delivery_date", "")
    if supplier_delivery_exceeds_requested_date(supplier_delivery_date, requested_delivery_date):
        return "rejected"
    return "completed"

########################
########################
########################
#MULTI AGENT STARTS HERE
########################
########################
########################

openai_api_key = os.getenv("OPENAI_API_KEY")

from smolagents import (
    ToolCallingAgent,
    OpenAIServerModel,
    tool,
)

model = OpenAIServerModel(
    model_id="gpt-4o-mini",
    api_key=openai_api_key
)


"""Set up tools for your agents to use, these should be methods that combine the database functions above
 and apply criteria to them to ensure that the flow of the system is correct."""


# Tools for inventory agent
@tool
def tool_get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Get the status of all the inventory at a given date

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    print(f"        TOOL (tool_get_all_inventory): called with as_of_date='{as_of_date}'")
    return get_all_inventory(as_of_date)

# Tool for get_stock_level
@tool
def tool_get_stock_level(item_name: str, as_of_date: str) -> Dict[str, int]:
    """
    Get the current stock level for a single item as of a given date.
    Args:
        item_name (str): Name of the item (e.g. "A4 paper").
        as_of_date (str): ISO-formatted date (YYYY-MM-DD).

    Returns:
        Dict[str, int]: {"item_name": "...", "current_stock": 123}
    """

    print(f"TOOL (tool_get_stock_level): called with item_name='{item_name}', as_of_date='{as_of_date}'")
    result = get_stock_level(item_name, as_of_date)
    return {"item_name": item_name, "current_stock": int(result["current_stock"].iloc[0])}

@tool
def tool_check_stock(item_name: str, as_of_date: str) -> Dict[str, Union[int, bool]]:
    """
    Check if a specific item is in stock and how many units are available.

    Args:
        item_name (str): Name of the item to check.
        as_of_date (str): ISO-formatted date (YYYY-MM-DD).

    Returns:
        Dict: {"item_name": "...", "current_stock": 123, "is_in_stock": True}
    """
    print(f"        TOOL (tool_check_stock): called with item_name='{item_name}', as_of_date='{as_of_date}'")
    stock = get_stock_level(item_name, as_of_date)
    qty = int(stock["current_stock"].iloc[0])
    return {
        "item_name": item_name,
        "current_stock": qty,
        "is_in_stock": qty > 0
    }

@tool
def tool_get_cash_balance(as_of_date: str) -> float:
    """
    Get the current cash balance as of a given date.

    Args:
        as_of_date (str): ISO-formatted date (YYYY-MM-DD).

    Returns:
        float: Current cash balance (sales revenue minus stock purchase costs).
    """
    print(f"        TOOL (tool_get_cash_balance): called with as_of_date='{as_of_date}'")
    return get_cash_balance(as_of_date)

@tool
def tool_record_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    transaction_date: str
) -> int:
    """
    Record a sale or stock order transaction in the database.

    Args:
        item_name (str): Name of the item (or None for cash balance adjustments).
        transaction_type (str): Either "sales" or "stock_orders".
        quantity (int): Number of units.
        price (float): Total price for the transaction.
        transaction_date (str): ISO-formatted date (YYYY-MM-DD).

    Returns:
        int: The ID of the newly created transaction record.
    """
    print(f"        TOOL (tool_record_transaction): called with item_name='{item_name}', transaction_type='{transaction_type}', quantity={quantity}, price={price}, transaction_date='{transaction_date}'")
    return create_transaction(item_name, transaction_type, quantity, price, transaction_date)

@tool
def tool_search_quotes(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Search historical quotes by keyword to find similar past requests.

    Args:
        search_terms (List[str]): Words to search for (e.g. ["A4 paper", "wedding"]).
        limit (int): Maximum number of results to return (default 5).

    Returns:
        List[Dict]: List of matching quotes with fields: original_request, total_amount,
                    quote_explanation, job_type, order_size, event_type, order_date.
    """
    print(f"TOOL (tool_search_quotes): called with search_terms={search_terms}, limit={limit}")
    return search_quote_history(search_terms, limit)

@tool
def tool_reorder_stock(item_name: str, quantity: int, date: str) -> Dict:
    """
    Place a stock reorder and return transaction details with ETA.

    Args:
        item_name: Exact catalog item name to reorder.
        quantity: Number of units to reorder.
        date: ISO date string "YYYY-MM-DD" for transaction date.

    Returns:
        Dict with ok, transaction_id, total_cost, and eta fields.
    """
    print(f"        TOOL (tool_reorder_stock): called with item_name='{item_name}', quantity={quantity}, date='{date}'")
    if item_name not in paper_supplies_lookup:
        return {"ok": False, "reason": f"Unknown item: {item_name}"}

    unit_price = paper_supplies_lookup[item_name]
    total_cost = round(unit_price * quantity, 2)

    tx_id = create_transaction(
        item_name=item_name,
        transaction_type="stock_orders",
        quantity=quantity,
        price=total_cost,
        date=date,
    )
    eta = get_supplier_delivery_date(date, quantity)
    return {"ok": True, "transaction_id": int(tx_id), "total_cost": total_cost, "eta": eta}

@tool
def tool_extract_items(customer_request: str) -> List[Dict]:
    """
    Extract structured item requests from a customer's message.

    Args:
        customer_request (str): Raw customer request text.

    Returns:
        list[dict]: A list of extracted item requests. Each dict contains:
            - item_name (str): The item name matched from the request.
            - quantity (int): The quantity for that item.
            - delivery_date (str): The parsed delivery date in YYYY-MM-DD format.
    
    """
    return deterministic_extract_items(customer_request)# , request_date)

@tool
def tool_generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """    
    return generate_financial_report(as_of_date)

@tool
def tool_search_quote_history(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - original_request
            - total_amount
            - quote_explanation
            - job_type
            - order_size
            - event_type
            - order_date
    """    
    return search_quote_history(search_terms, limit)

# AGENTS defined here
# Set up your agents and create an orchestration agent that will manage them.

#---
# ZJA - Some Helper functions to extract customer requests
#---
def normalize_request_text(customer_request: str) -> str:
    """
    Normalize a customer request into a predictable lowercase format.

    This keeps the raw meaning intact while making later parsing easier by:
    - lowercasing the text
    - collapsing repeated whitespace
    - trimming surrounding spaces
    """

    normalized = customer_request.lower()
    normalized = re.sub(r"[\t\r]+", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()

def split_request_lines(customer_request: str) -> list[str]:
    """Return non-empty normalized request lines without bullet prefixes."""
    customer_request = customer_request.replace("\\r\\n", "\n").replace("\\n", "\n")
    lines = []
    for raw_line in customer_request.splitlines():
        line = normalize_request_text(raw_line)
        line = re.sub(r"^[\-\*\u2022]+\s*", "", line)
        if line:
            lines.append(line)
    return lines

def extract_delivery_date(customer_request: str) -> str:
    """
    Extract a delivery date from a customer request and normalize it to YYYY-MM-DD.

    Supports:
    - YYYY-MM-DD
    - Month DD, YYYY
    - DD Month YYYY

    Returns an empty string when no valid date is found.
    """
    import re

    text = normalize_request_text(customer_request)

    patterns = [
        r"\b\d{4}-\d{2}-\d{2}\b",
        r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b",
        r"\b\d{1,2}\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{4}\b",
    ]

    raw_date = None
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            raw_date = match.group(0)
            break

    if not raw_date:
        return ""

    date_text = raw_date.replace(",", "")

    for fmt in ("%Y-%m-%d", "%B %d %Y", "%d %B %Y"):
        try:
            return datetime.strptime(date_text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue

    # return ""

def extract_quantity_from_text(text: str) -> int:
    """Extract the first quantity from a line or request fragment."""
    match = re.search(r"\b(\d{1,3}(?:,\d{3})*|\d+)\b", text)
    if not match:
        return 1
    return int(match.group(1).replace(",", ""))

def extract_quantity_before_position(text: str, position: int) -> int:
    """Extract the closest quantity that appears before a match position."""
    prefix = text[:position]
    matches = re.findall(r"\b(\d{1,3}(?:,\d{3})*|\d+)\b", prefix)
    if not matches:
        return 1
    return int(matches[-1].replace(",", ""))

def resolve_catalog_item(item_text: str) -> str:
    """Map free-text item descriptions to a known catalog item name."""
    text = normalize_request_text(item_text)

    for item_name in catalog_item_names:
        if item_name.lower() in text:
            return item_name
        for alias in catalog_item_aliases.get(item_name, []):
            if alias in text:
                return item_name

    return ""

def find_item_mentions_in_text(text: str) -> list[tuple[int, int, str]]:
    """Find all catalog item mentions in text, ordered by appearance."""
    normalized = normalize_request_text(text)
    mentions = []

    for item_name in catalog_item_names:
        candidates = [item_name.lower(), *catalog_item_aliases.get(item_name, [])]
        for alias in candidates:
            pattern = rf"(?<!\w){re.escape(alias)}(?!\w)"
            for match in re.finditer(pattern, normalized):
                mentions.append((match.start(), match.end(), item_name))

    mentions.sort(key=lambda match: (match[0], -(match[1] - match[0])))

    selected = []
    last_end = -1
    for start, end, item_name in mentions:
        if start < last_end:
            continue
        selected.append((start, end, item_name))
        last_end = end

    return selected

def find_requested_item_mentions(customer_request: str) -> list[str]:
    """
    Find catalog item names mentioned in a customer request.

    Returns the matching item names in the order they appear in the request.
    """
    found = []
    seen = set()

    for _, _, item_name in find_item_mentions_in_text(customer_request):
        if item_name not in seen:
            found.append(item_name)
            seen.add(item_name)

    return found

def extract_quantity_for_item(customer_request: str, item_name: str) -> int:
    """
    Extract a quantity for a specific item from a customer request.

    Looks for numbers near the item mention and falls back to 1 if none is found.
    """
    for line in split_request_lines(customer_request):
        for start, _, resolved in find_item_mentions_in_text(line):
            if resolved == item_name:
                return extract_quantity_before_position(line, start)

    return 1

def build_requested_items(customer_request: str) -> list[dict]:
    """
    Build a simple structured item list from a customer request.

    This combines item mentions, quantities, and delivery date into one output.
    """
    delivery_date = extract_delivery_date(customer_request)
    items = []

    for line in split_request_lines(customer_request):
        for start, _, item_name in find_item_mentions_in_text(line):
            items.append({
                "item_name": item_name,
                "quantity": extract_quantity_before_position(line, start),
                "delivery_date": delivery_date
            })

    return items

def deterministic_extract_items(customer_request: str) -> list:
    return build_requested_items(customer_request)

# --- ZJA End Helper Functions

def inventory_agent_run(requested_items: list, as_of_date: str) -> list:
    """
    Check stock availability for all requested items.

    Args:
        requested_items: List of dicts with 'item_name' and 'quantity' keys
        as_of_date: Date to check stock as of (YYYY-MM-DD)

    Returns:
        List of dicts with stock status for each item
    """
    print("        TOOL: tool_check_stock")
    results = []
    for item in requested_items:
        item_name = item["item_name"]
        requested_qty = item["quantity"]
        
        stock_info = tool_check_stock(item_name, as_of_date)
        
        stock_info["requested_quantity"] = requested_qty
        stock_info["can_fulfill"] = stock_info["current_stock"] >= requested_qty
        
        results.append(stock_info)
    
    return results
inventory_agent = CodeAgent(
    tools=[tool_check_stock, tool_get_all_inventory],
    model=model,
    name="inventory_agent",
    description="Checks if requested items are available in inventory. Returns stock levels and fulfillment status for each item.",
    max_steps=5,
)

# 3. Pricing Agent
@tool
def tool_calculate_price(item_name: str, quantity: int) -> Dict[str, Union[float, int]]:
    """
    Calculate the total price for a given item and quantity.

    Args:
        item_name (str): Name of the item.
        quantity (int): Number of units.

    Returns:
        Dict: {"item_name": "...", "quantity": 100, "unit_price": 0.05, "total_price": 5.00}
    """
    print(f"        TOOL (tool_calculate_price): called with item_name='{item_name}', quantity={quantity}")
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    item_row = inventory_df[inventory_df["item_name"] == item_name]
    
    if item_row.empty:
        return {
            "item_name": item_name,
            "quantity": quantity,
            "unit_price": 0.0,
            "total_price": 0.0,
            "error": "Item not found in inventory"
        }
    
    unit_price = float(item_row["unit_price"].iloc[0])
    price = unit_price * quantity

    discount = round(calculate_discount(quantity) * price, 2)

    total_price = round(price - discount, 2)
    
    return {
        "item_name": item_name,
        "quantity": quantity,
        "unit_price": unit_price,
        "total_price": total_price,
        "discount": discount,
    }
def pricing_agent_run(requested_items: list) -> list:
    """
    Calculate the price for all requested items.

    Args:
        requested_items: List of dicts with 'item_name' and 'quantity' keys

    Returns:
        List of dicts with pricing info for each item, plus a 'grand_total'
    """
    print("        TOOL: tool_calculate_price")
    results = []
    grand_total = 0.0
    
    for item in requested_items:
        price_info = tool_calculate_price(item["item_name"], item["quantity"])
        grand_total += price_info["total_price"]
        results.append(price_info)
    
    results.append({"grand_total": round(grand_total, 2)})
    return results

pricing_agent = CodeAgent(
    tools=[tool_calculate_price],
    model=model,
    name="pricing_agent",
    description="Calculates the total price for requested items based on current unit prices.",
    max_steps=5,
)

# 4. Ordering Agent
@tool
def tool_check_order_feasibility(
    item_name: str,
    quantity: int,
    as_of_date: str
) -> Dict[str, Union[str, bool, float, int]]:
    """
    Check if an order can be fulfilled based on stock and cash availability.

    Args:
        item_name (str): Name of the item.
        quantity (int): Number of units requested.
        as_of_date (str): ISO-formatted date (YYYY-MM-DD).

    Returns:
        Dict: {"can_fulfill": True/False, "reason": "...", "estimated_cost": 12.50}
    """
    print(f"TOOL (tool_check_order_feasibility): called with item_name='{item_name}', quantity={quantity}, as_of_date='{as_of_date}'")
    # Check stock
    stock_info = tool_check_stock(item_name, as_of_date)
    if not stock_info["is_in_stock"] or stock_info["current_stock"] < quantity:
        return {
            "can_fulfill": False,
            "reason": f"Insufficient stock. Available: {stock_info['current_stock']}, Requested: {quantity}",
            "estimated_cost": 0.0
        }
    
    # Check cash
    cash = tool_get_cash_balance(as_of_date)
    
    # Calculate cost
    price_info = tool_calculate_price(item_name, quantity)
    estimated_cost = price_info["total_price"]
    
    # We need enough cash to cover the sale (cash comes from previous sales)
    if cash < estimated_cost:
        return {
            "can_fulfill": False,
            "reason": f"Insufficient cash balance. Available: ${cash:.2f}, Required: ${estimated_cost:.2f}",
            "estimated_cost": estimated_cost
        }
    
    return {
        "can_fulfill": True,
        "reason": "Order can be fulfilled",
        "estimated_cost": estimated_cost
    }
def ordering_agent_run(
    requested_items: list,
    as_of_date: str,
    customer_delivery_date: str = None
) -> Dict:
    """
    Decide whether to approve, partial-fulfill, or reject an order.
    Automatically reorders if stock is insufficient and cash is available.

    Args:
        requested_items: List of dicts with 'item_name' and 'quantity'
        as_of_date: Date to check as of (YYYY-MM-DD)
        customer_delivery_date: Optional requested delivery date

    Returns:
        Dict: Order decision with status, details, and reorder actions
    """
    print("        TOOL: tool_check_stock")
    print("        TOOL: tool_get_cash_balance")
    decisions = []
    reorder_actions = []
    can_fulfill_all = True

    for item in requested_items:
        item_name = item["item_name"]
        requested_qty = item["quantity"]
        
        # Check stock
        stock_info = tool_check_stock(item_name, as_of_date)
        current_stock = stock_info["current_stock"]
        
        if current_stock >= requested_qty:
            # Enough stock, no reorder needed
            decisions.append({
                "item_name": item_name,
                "can_fulfill": True,
                "reason": "Sufficient stock available",
                "current_stock": current_stock,
                "requested_quantity": requested_qty,
                "needs_reorder": False
            })
        else:
            # Insufficient stock - try to reorder
            can_fulfill_all = False
            reorder_qty = max(200, requested_qty - current_stock)
            
            # Check cash before reordering
            cash = tool_get_cash_balance(as_of_date)
            unit_price = paper_supplies_lookup.get(item_name, 0.0)
            reorder_cost = unit_price * reorder_qty
            
            if cash >= reorder_cost:
                # Reorder is affordable
                print("        TOOL: tool_reorder_stock")
                reorder_result = tool_reorder_stock(item_name, reorder_qty, as_of_date)
                if reorder_result.get("ok"):
                    decisions.append({
                        "item_name": item_name,
                        "can_fulfill": True,
                        "reason": f"Reorder placed. ETA: {reorder_result.get('eta')}",
                        "current_stock": current_stock,
                        "requested_quantity": requested_qty,
                        "needs_reorder": True,
                        "reorder_transaction_id": reorder_result.get("transaction_id"),
                        "reorder_eta": reorder_result.get("eta")
                    })
                    reorder_actions.append(reorder_result)
                else:
                    decisions.append({
                        "item_name": item_name,
                        "can_fulfill": False,
                        "reason": f"Reorder failed: {reorder_result.get('reason')}",
                        "current_stock": current_stock,
                        "requested_quantity": requested_qty,
                        "needs_reorder": False
                    })
            else:
                decisions.append({
                    "item_name": item_name,
                    "can_fulfill": False,
                    "reason": f"Insufficient cash to reorder. Available: ${cash:.2f}, Required: ${reorder_cost:.2f}",
                    "current_stock": current_stock,
                    "requested_quantity": requested_qty,
                    "needs_reorder": False
                })

    # Calculate delivery date if completed
    delivery_date = customer_delivery_date
    if not delivery_date:
        max_qty = max(item["quantity"] for item in requested_items)
        delivery_date = get_supplier_delivery_date(as_of_date, max_qty)

    return {
        "order_status": "completed" if can_fulfill_all else "partial_or_rejected",
        "decisions": decisions,
        "reorder_actions": reorder_actions,
        "estimated_delivery_date": delivery_date
    }

ordering_agent = CodeAgent(
    tools=[tool_check_order_feasibility, 
           tool_get_cash_balance, 
           tool_generate_financial_report, 
           tool_search_quote_history
           ],
    model=model,
    name="ordering_agent",
    description="Decides whether an order can be fulfilled based on stock levels and cash balance. Returns approval status and delivery date.",
    max_steps=5,
)


# 5. Recording Agent
def recording_agent_run(
    approved_items: list,
    transaction_date: str,
    grand_total: float
) -> list:
    """
    Record all approved sales transactions in the database.

    Args:
        approved_items: List of dicts with 'item_name', 'quantity', 'total_price'
        transaction_date: Date of the transaction (YYYY-MM-DD)
        grand_total: Total order amount

    Returns:
        List of dicts with transaction IDs and status
    """
    print("        TOOL: tool_record_transaction")
    results = []
    
    for item in approved_items:
        tx_id = tool_record_transaction(
            item_name=item["item_name"],
            transaction_type="sales",
            quantity=item["quantity"],
            price=item["total_price"],
            transaction_date=transaction_date
        )
        
        results.append({
            "item_name": item["item_name"],
            "quantity": item["quantity"],
            "price": item["total_price"],
            "transaction_id": tx_id,
            "status": "recorded"
        })
    
    return results

recording_agent = CodeAgent(
    tools=[tool_record_transaction],
    model=model,
    name="recording_agent",
    description="Records approved sales transactions into the database. Returns transaction IDs for confirmation.",
    max_steps=5,
)

# 6. Orchestrator Agent
orchestrator_agent = CodeAgent(
    tools=[
        tool_get_all_inventory,
        tool_search_quotes,
        tool_get_cash_balance,
        tool_check_order_feasibility,
        tool_reorder_stock,
        tool_record_transaction,
        tool_check_stock,
        tool_calculate_price,
        tool_extract_items
    ],
    model=model,
    name="orchestrator_agent",
    description="Coordinates extraction, inventory, pricing, ordering and recording.",
    max_steps=10
)

# def orchestrator_agent_run(customer_request: str, request_date: str) -> Dict:
#     """
#     Main orchestrator: calls all 5 agents in sequence to handle a customer request.
    
#     Args:
#         customer_request: Raw customer message
#         request_date: Date of request (YYYY-MM-DD)
    
#     Returns:
#         Dict: Order processing result
#     """
#     print(f"  [1/5] Extracting items from request...")
#     extracted_items = deterministic_extract_items(customer_request) #, request_date)
#     print(f"        Found {len(extracted_items)} items:")
#     for item in extracted_items:
#         print(
#             f"        - {item['item_name']}: {item['quantity']} units, order date {request_date}"
#         )
#     print(f"        Extraction complete")

#     if not extracted_items:
#         print("        No items extracted. Skipping downstream processing until extraction is redesigned.")
#         return {"status": "rejected", "reason": "No items extracted"}
    
#     print("")
#     print(f"  [2/5] Checking inventory...")
#     stock_check = inventory_agent_run(extracted_items, request_date)
#     for item in stock_check:    
#         dot = status_dot(item["can_fulfill"])
#         print(f"        {dot} {item['item_name']}: {item['current_stock']} in stock, {item['requested_quantity']} requested, can fulfill: {item['can_fulfill']}")

#     print("")
#     print(f"  [3/5] Calculating prices...")
#     pricing = pricing_agent_run(extracted_items)
#     grand_total = [r for r in pricing if "grand_total" in r][0]["grand_total"]
#     # discount = [r for r in pricing if "discount" in r][0]["discount"]
    
#     print(f"        Grand total: ${grand_total:.2f}")
#     # print(f"        Discount   : ${discount:.2f}")

#     print("")
#     print(f"  [4/5] Checking order feasibility...")
#     order_decision = ordering_agent_run(extracted_items, request_date)
    
#     print(f"        Status: {order_decision['order_status']}")
#     for decision in order_decision.get("decisions", []):
#         dot = status_dot(decision.get("can_fulfill", False), decision.get("needs_reorder", False))
#         print(
#             f"        {dot} {decision['item_name']}: {decision['reason']}"
#         )
    
#     # Print reorder actions if any
#     for action in order_decision.get("reorder_actions", []):
#         print(f"        Reorder placed: transaction #{action.get('transaction_id')}, ETA: {action.get('eta')}")

#     requested_delivery_date = extracted_items[0].get("delivery_date") if extracted_items else ""
#     status = resolve_order_status(order_decision, requested_delivery_date)

#     if status != "completed":
#         icon, status_text = order_status_display(status)
#         print(f"  {icon} {status_text}")

#         if status == "rejected":
#             supplier_delivery_date = order_decision.get("estimated_delivery_date", "")
#             return {
#                 "status": status,
#                 "reason": f"Supplier delivery date {supplier_delivery_date} exceeds requested date {requested_delivery_date}",
#                 "reorder_actions": order_decision.get("reorder_actions", []),
#             }

#         items_to_record = []
#         for item in extracted_items:
#             decision = next((d for d in order_decision.get("decisions", []) if d["item_name"] == item["item_name"]), None)
#             if decision and not decision.get("needs_reorder", False):
#                 price_info = [p for p in pricing if "item_name" in p and p["item_name"] == item["item_name"]][0]
#                 items_to_record.append({
#                     "item_name": item["item_name"],
#                     "quantity": item["quantity"],
#                     "total_price": price_info["total_price"]
#                 })

#         if items_to_record:
#             print("")
#             print(f"  [5/5] Recording transactions for fulfillable items...")
#             recording_result = recording_agent_run(items_to_record, request_date, grand_total)
#             for r in recording_result:
#                 print(f"        {r['item_name']}: transaction #{r['transaction_id']}")

#         return {
#             "status": status,
#             "reason": status_text,
#             "transactions": items_to_record,
#             "reorder_actions": order_decision.get("reorder_actions", []),
#         }

#     print("")
#     print(f"  [5/5] Recording transactions...")
#     items_to_record = []
#     for item in extracted_items:
#         price_info = [p for p in pricing if "item_name" in p and p["item_name"] == item["item_name"]][0]
#         items_to_record.append({
#             "item_name": item["item_name"],
#             "quantity": item["quantity"],
#             "total_price": price_info["total_price"]
#         })
    
#     recording_result = recording_agent_run(items_to_record, request_date, grand_total)
#     for r in recording_result:
#         print(f"        {r['item_name']}: transaction #{r['transaction_id']}")
    
#     icon, status_text = order_status_display("completed")
#     print(f"  {icon} {status_text}")
    
#     return {
#         "status": "completed",
#         "items": extracted_items,
#         "grand_total": grand_total,
#         "transactions": recording_result,
#         "reorder_actions": order_decision.get("reorder_actions", [])
#     }
# Run your test scenarios by writing them here. Make sure to keep track of them.

def run_test_scenarios():
    
    print("0. Initializing Database...")
    init_database(db_engine)
    try:
        quote_requests_sample = pd.read_csv("quote_requests_sample.csv")
        quote_requests_sample["request_date"] = pd.to_datetime(
            quote_requests_sample["request_date"], format="%m/%d/%y", errors="coerce"
        )
        quote_requests_sample.dropna(subset=["request_date"], inplace=True)
        quote_requests_sample = quote_requests_sample.sort_values("request_date")
    except Exception as e:
        print(f"FATAL: Error loading test data: {e}")
        return

    # Get initial state
    initial_date = quote_requests_sample["request_date"].min().strftime("%Y-%m-%d")
    report = generate_financial_report(initial_date)
    current_cash = report["cash_balance"]
    current_inventory = report["inventory_value"]

    results = []

    quote_requests_sample = quote_requests_sample

    for idx, row in quote_requests_sample.iterrows():

        request_date = row["request_date"].strftime("%Y-%m-%d")

        print(f"\n=== Customer Request {idx+1} ===")
        print(f"Context: {row['job']} organizing {row['event']}")
        print(f"Request Date: {request_date}")
        print(f"Cash Balance: ${current_cash:.2f}")
        print(f"Inventory Value: ${current_inventory:.2f}")


        print(f" =====> Order details: {row['request']}")


        # response = orchestrator_agent_run(row['request'], request_date)

        response = orchestrator_agent.run(
            f"""
            Handle this customer request dated {request_date}.

            Customer request:
            {row['request']}

            You must use tools as the source of truth. Do not invent, assume, rename, or fill in any missing business data.

            Required process:
            1. Call `tool_get_all_inventory(as_of_date)` first and use it as the inventory snapshot.
            2. Call `tool_extract_items(customer_request)` to get the structured item list.
            3. If no items are extracted, return failure immediately.
            4. For each extracted item, call `tool_check_stock(item_name, as_of_date)`.
            5. For each extracted item, call `tool_calculate_price(item_name, quantity)`.
            6. If any item cannot be fulfilled from stock, call `tool_check_order_feasibility(item_name, quantity, as_of_date)`.
            7. If a reorder is needed and feasible, call `tool_reorder_stock(item_name, quantity, as_of_date)` and store the returned reorder result.
            8. If the order is approved, call `tool_record_transaction(item_name, "sales", quantity, total_price, transaction_date)` once per fulfilled item and store the returned transaction result.

            Strict rules:
            - Never invent item names, quantities, prices, totals, delivery dates, stock levels, transaction ids, or reorder details.
            - Only use values returned by tools.
            - `items` must come from `tool_extract_items` plus tool results.
            - `grand_total` must be the sum of `tool_calculate_price(... )["total_price"]` values only.
            - `transactions` must contain only actual results returned by `tool_record_transaction`.
            - `reorder_actions` must contain only actual results returned by `tool_reorder_stock`.
            - If an item is unknown, unextractable, or unsupported by tools, return failure.
            - If any required tool step is missing or fails, do not guess a replacement.
            - An order must not be partially fulfilled. In this case `status` must be `"failure"`.
            - If `status` is `"success"`, `transactions` must not be empty.
            - If `status` is `"failure"`, `transactions` should be `[]` unless a transaction was actually recorded before the failure was detected.

            Return exactly a Python dict with these keys:
            - status
            - reason
            - items
            - grand_total
            - transactions
            - reorder_actions
            """
        )

        # Update state
        report = generate_financial_report(request_date)
        current_cash = report["cash_balance"]
        current_inventory = report["inventory_value"]

        print(f"Response: {response}")
        print(f"Updated Cash: ${current_cash:.2f}")
        print(f"Updated Inventory: ${current_inventory:.2f}")

        if response["status"] == "success":
            results.append(
                {
                    "request_id": idx + 1,
                    "request_date": request_date,
                    "cash_balance": current_cash,
                    "inventory_value": current_inventory,
                    "items": response["items"],
                    "response_status": response["status"],
                }
            )
        else:
            results.append(
                {
                    "request_id": idx + 1,
                    "request_date": request_date,
                    "cash_balance": current_cash,
                    "inventory_value": current_inventory,
                    "response_reason": response["reason"],
                    "response_status": response["status"],
                }
            )

        time.sleep(1)

    # Final report
    final_date = quote_requests_sample["request_date"].max().strftime("%Y-%m-%d")
    final_report = generate_financial_report(final_date)
    print("\n===== FINAL FINANCIAL REPORT =====")
    print(f"Final Cash: ${final_report['cash_balance']:.2f}")
    print(f"Final Inventory: ${final_report['inventory_value']:.2f}")

    # Save results
    pd.DataFrame(results).to_csv("test_results.csv", index=False)
    return results


if __name__ == "__main__":
  
    # Initialize the database first
    init_database(db_engine)

    results = run_test_scenarios()
    
    
