import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key is missing from .env")
client = genai.Client(api_key=api_key)
MODEL = "gemini-3.5-flash-lite"
MAX_ROUNDS = 5

orders = {
    "ORD1001": {
        "order_id": "ORD1001",
        "customer_id": "CUST101",
        "status": "Shipped",
        "expected_delivery": "30 December 2026"
    },
    "ORD1002": {
        "order_id": "ORD1002",
        "customer_id": "CUST102",
        "status": "Processing",
        "expected_delivery": "2 January 2027"
    }
}

customers = {
    "CUST101": {
        "customer_id": "CUST101",
        "name": "Arun Kumar",
        "email": "arun@example.com"
    },
    "CUST102": {
        "customer_id": "CUST102",
        "name": "Priya Sharma",
        "email": "priya@example.com"
    }
}

def get_order_status(order_id):
    order_id = order_id.upper()
    if order_id in orders:
        return orders[order_id]
    return {"error": "Order not found"}

def get_customer(customer_id):
    customer_id = customer_id.upper()
    if customer_id in customers:
        return customers[customer_id]
    return {"error": "Customer not found"}

def calculate_discount(amount, percent):
    discount = amount * percent / 100
    final_amount = amount - discount
    return {
        "original_amount": amount,
        "discount_percent": percent,
        "discount_amount": round(discount, 2),
        "final_amount": round(final_amount, 2)
    }

tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_order_status",
            description=(
                "Use this tool when the user asks about the status, "
                "shipping progress, or expected delivery of a specific "
                "order. Provide the order ID. Returns order status, "
                "customer ID, and expected delivery date."
            ),
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "order_id": types.Schema(
                        type=types.Type.STRING,
                        description="The order ID, such as ORD1001"
                    )
                },
                required=["order_id"]
            )
        ),
        types.FunctionDeclaration(
            name="get_customer",
            description=(
                "Use this tool when the user asks for details about "
                "a specific customer, such as their name or email. "
                "Provide the customer ID. Returns the customer's "
                "ID, name, and email address."
            ),
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "customer_id": types.Schema(
                        type=types.Type.STRING,
                        description="The customer ID, such as CUST101"
                    )
                },
                required=["customer_id"]
            )
        ),
        types.FunctionDeclaration(
            name="calculate_discount",
            description=(
                "Use this tool when the user asks to calculate a "
                "discount or discounted price. Provide the original "
                "amount and discount percentage. Returns the "
                "discount amount and final price."
            ),
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "amount": types.Schema(
                        type=types.Type.NUMBER,
                        description="The original price or amount"
                    ),
                    "percent": types.Schema(
                        type=types.Type.NUMBER,
                        description="The discount percentage"
                    )
                },
                required=["amount", "percent"]
            )
        )
    ]
)

tool_functions = {
    "get_order_status": get_order_status,
    "get_customer": get_customer,
    "calculate_discount": calculate_discount
}
config = types.GenerateContentConfig(
    tools=[tool],
    tool_config=types.ToolConfig(
        function_calling_config=types.FunctionCallingConfig(
            mode="AUTO"
        )
    )
)
def print_conversation(contents):
    print("\nFull Conversation History")
    print("=" * 70)

    for index, message in enumerate(contents, start=1):
        print(f"\nMessage {index} | Role: {message.role}")

        for part in message.parts or []:
            if part.text:
                print("Text:", part.text)

            if part.function_call:
                print("Function Call:", part.function_call.name)
                print("Arguments:", dict(part.function_call.args))

            if part.function_response:
                print("Function Response:", part.function_response.name)
                print(
                    "Result:",
                    json.dumps(
                        dict(part.function_response.response),
                        indent=2
                    )
                )

    print("\n" + "=" * 70)
def run_tool(name, arguments):
    if name not in tool_functions:
        return {"error": f"Unknown tool: {name}"}

    try:
        return tool_functions[name](**arguments)
    except Exception as e:
        return {"error": str(e)}
def run_tool_loop(question):
    print("\n" + "#" * 70)
    print("Question:", question)
    print("#" * 70)
    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )
    ]
    final_answer = None

    for round_number in range(1, MAX_ROUNDS + 1):
        print(f"\n--- LLM Round {round_number} ---")

        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=config
        )

        model_message = response.candidates[0].content
        contents.append(model_message)

        function_calls = [
            part.function_call
            for part in model_message.parts or []
            if part.function_call
        ]

        if not function_calls:
            final_answer = response.text
            print("\nFinal Answer:")
            print(final_answer)
            break

        function_responses = []

        for function_call in function_calls:
            name = function_call.name
            arguments = dict(function_call.args)

            print(f"\nTool requested: {name}({arguments})")

            result = run_tool(name, arguments)

            print("Tool result:", result)

            function_responses.append(
                types.Part.from_function_response(
                    name=name,
                    response={"result": result}
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=function_responses
            )
        )

    if final_answer is None:
        print("\nMaximum tool rounds reached. No final text response.")

    print_conversation(contents)

    return final_answer

questions = [
    "What is the current status of order ORD1001?",
    "Find the name and email of customer CUST102.",
    "Calculate the discount and final price for 1500 with a 20 percent discount.",
    "Check order ORD1002 and tell me the customer's name and email.",
    "Explain the difference between an order and a customer in simple words."
]
try:
    for question in questions:
        run_tool_loop(question)
finally:
    client.close()
