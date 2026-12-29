# Reflection

## I. Agent Workflow

This project uses `smolagents` with a single orchestrator and four specialized worker agents (project limit = 5 agents).

The workflow is organized as follows:

1. The orchestrator receives the customer request and request date.
2. It first calls `tool_get_all_inventory()` to obtain the latest inventory snapshot.
3. It extracts structured items from the request using `tool_extract_items()`.
4. The inventory agent checks stock with `tool_check_stock()`
5. The pricing agent calculates item totals with `tool_calculate_price()`, including bulk discounts.
6. The ordering logic respectively checks feasibility using stock, cash balance, and supplier delivery timing via `tool_check_order_feasibility()`, `tool_get_cash_balance()`, `tool_reorder_stock()`, and `get_supplier_delivery_date()`.
7. If the order is approved, the recording stage writes sales transactions with `tool_record_transaction()` and returns the recorded transaction ids.

This design was chosen as it keeps parts separate (extraction, inventory, pricning, ordering & recording), while orchestrator controls the overall decisions flow. Deterministic Helper functions are used as needed to facilitate corresponding sections.

## II. Evaluation Results

The latest evaluation run shows that the system can successfully process valid requests and reject requests that cannot be fulfilled.
The final counts were:
- Successful orders: 3
- Rejected or unfulfilled orders: 17

### II.i. Strengths:
- Successful orders were recorded in the database correctly.
- A Streamlit interface  available to query tables in the Database as well as a Reporting Dashboard which shows, amongst other things, the daily cash flow over the period.
```
SQL> SELECT item_name, transaction_type, units, price, transaction_date FROM transactions;
     +----+---------------+----------------------+-------+--------+-------------------+ 
     | id |   item_name   |   transaction_type   | units | price  | transaction_date  | 
     +----+---------------+----------------------+-------+--------+-------------------+ 
     | 19 | Glossy paper  | sales                |  200  | 38.8   | 2025-04-01        | 
     | 20 | Cardstock     | sales                |  100  | 14.55  | 2025-04-01        | 
     | 21 | Colored paper | sales                |  100  | 9.7    | 2025-04-01        | 
     | 22 | A4 paper      | stock_orders         |  228  | 11.4   | 2025-04-08        | 
     | 23 | A4 paper      | sales                |  500  | 23.75  | 2025-04-08        | 
     | 24 | Cardstock     | sales                |  200  | 29.1   | 2025-04-08        | 
     | 25 | Glossy paper  | sales                |  500  | 95     | 2025-04-08        | 
     | 26 | Cardstock     | sales                |  300  | 43.65  | 2025-04-08        | 
     +----+---------------+----------------------+-------+--------+-------------------+ 
```
- The system can reject impossible requests with a clear reason.
- Inventory and pricing are handled consistently from the database and tool outputs.
- The workflow can process both straightforward and unsupported requests.

### II.ii. Limitations:
- Some request still fail as item names do not exactly match supported catalog item names.
- Requests are free text received in mail; vague wording, typos, synonyms can be hard to detect, therefore missing important sales opportunities.
- I have made the choice not to partially fulfill orders. This can be easily adapted.

## III. Improvements
1. Improve item matching.
   Allowing a more flexible matcher would reduce failures due to alternative product names and customer wording.

2. Improve the reporting functions.
   The reporting is still very "verbose". A more structured reporting would improve traceability for evaluation (a new future agent).
