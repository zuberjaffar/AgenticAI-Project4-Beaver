## UDACITY - Agentic AI - Project 4 - Beaver - Reflection.MD file

## Agent Workflow

The workflow is organized as a simple orchestration pipeline.

The `Orchestrator` receives the customer request and request date, then sends the text to the `Extraction` stage. Extraction is deterministic and split into smaller helpers so it is easier to reason about: `normalize_request_text()`, `split_request_lines()`, `extract_delivery_date()`, `find_item_mentions_in_text()`, and `extract_quantity_before_position()`. This design was chosen to keep parsing transparent and debuggable instead of relying on a black-box model for item detection.

Next, the `Inventory` stage checks stock with `tool_check_stock()`, and the `Pricing` stage calculates item totals with `tool_calculate_price()`. After that, the `Ordering` stage applies business rules using stock, cash balance, and supplier lead time. It can reorder missing items through `tool_reorder_stock()` and uses `get_supplier_delivery_date()` to estimate delivery time.

The branching logic is intentional:
- If the supplier ETA is later than the customer deadline, the request is rejected.
- If the order can be fulfilled within the deadline, the order is completed.
- The recording stage is only reached for non-rejected orders, and it writes sales transactions through `tool_record_transaction()`.

This architecture was chosen because it separates concerns cleanly: extraction, inventory, pricing, ordering, and recording each have one responsibility, while the orchestrator controls the decision flow.

## Evaluation Results

The log file `ZJA_project_work.log` shows the system processing a batch of requests with mixed outcomes. The final counts were:

- completed not requiring stock refill: 1 customer order
- completed awaiting delivery fom supplier: 11 cusotmer orders
- rejected: 8 customer orders, reason is provided for each

## Improvements

1. Improve item classification coverage.
   Some requests still depend on manual aliases. A more complete synonym map or a lightweight semantic matcher would reduce missed items like alternate paper names and packaging descriptions.

2. Make deadline evaluation more explicit in the order output.
   The final response could include the customer deadline, supplier ETA, and a short reason string in a normalized structure for easier reporting.
   The applied discount could also be reported back to the customer.
