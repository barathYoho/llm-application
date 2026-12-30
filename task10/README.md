# Task 8 – The Tool Loop

## Objective
Implement a reusable tool-calling loop using the Gemini API.

## Tools Implemented
1. `get_order_status(order_id)` – Retrieves order status and expected delivery.
2. `get_customer(customer_id)` – Retrieves customer name and email.
3. `calculate_discount(amount, percent)` – Calculates discount and final price.

## Concepts Covered
- Tool loop
- Function declarations and JSON schemas
- Tool descriptions
- Multiple tool calls
- Tool responses
- Conversation history
- Maximum five tool rounds

## Testing
Five questions were tested:
- Order status lookup
- Customer information lookup
- Discount calculation
- Multiple tool calls in one question
- A general question that does not require a tool

## Bonus Challenge
Specific tool descriptions help the model select the correct function. Vague descriptions can cause incorrect tool selection because they do not clearly explain when a tool should be used or what it returns.

## Files
- `task8.py`
- `task8_output.txt`
- `.gitignore`