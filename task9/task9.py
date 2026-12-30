
import asyncio
import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=API_KEY)

MODEL = "gemini-3.5-flash-lite"


orders = {
    1001: {"status": "Shipped", "customer_id": 5},
    1002: {"status": "Processing", "customer_id": 5},
    1003: {"status": "Delivered", "customer_id": 8}
}

customers = {
    5: {"name": "Rahul", "email": "rahul@example.com"},
    8: {"name": "Priya", "email": "priya@example.com"}
}


async def get_order_status(order_id):

    if not isinstance(order_id, int) or isinstance(order_id, bool):
        raise ValueError("order_id must be an integer")

    if order_id not in orders:
        raise ValueError(f"Order {order_id} not found")

    return orders[order_id]


async def get_customer_details(customer_id):

    if not isinstance(customer_id, int) or isinstance(customer_id, bool):
        raise ValueError("customer_id must be an integer")

    if customer_id not in customers:
        raise ValueError(f"Customer {customer_id} not found")

    return customers[customer_id]


order_function = types.FunctionDeclaration(
    name="get_order_status",
    description="Get the status of an order using its ID.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "order_id": {"type": "integer"}
        },
        "required": ["order_id"]
    }
)

customer_function = types.FunctionDeclaration(
    name="get_customer_details",
    description="Get customer information using customer ID.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "customer_id": {"type": "integer"}
        },
        "required": ["customer_id"]
    }
)

tool = types.Tool(
    function_declarations=[
        order_function,
        customer_function
    ]
)

tool_config = types.GenerateContentConfig(
    tools=[tool],
    tool_config=types.ToolConfig(
        function_calling_config=types.FunctionCallingConfig(
            mode="ANY"
        )
    ),
    temperature=0
)


async def generate_with_retry(contents, config=None, max_retries=5):

    for attempt in range(max_retries):

        try:
            return await client.aio.models.generate_content(
                model=MODEL,
                contents=contents,
                config=config
            )

        except Exception as error:

            error_message = str(error)

            retryable = (
                "503" in error_message
                or "UNAVAILABLE" in error_message
                or "429" in error_message
                or "RESOURCE_EXHAUSTED" in error_message
            )

            if retryable and attempt < max_retries - 1:

                wait_time = 2 ** attempt

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying in {wait_time} seconds..."
                )

                await asyncio.sleep(wait_time)

            else:
                raise

    raise RuntimeError("Gemini request failed after retries.")


async def execute_tool(name, arguments):

    try:

        if not isinstance(arguments, dict):
            raise ValueError("Arguments must be a JSON object")

        if name == "get_order_status":

            if "order_id" not in arguments:
                raise ValueError(
                    "Missing required argument: order_id"
                )

            result = await get_order_status(
                arguments["order_id"]
            )

        elif name == "get_customer_details":

            if "customer_id" not in arguments:
                raise ValueError(
                    "Missing required argument: customer_id"
                )

            result = await get_customer_details(
                arguments["customer_id"]
            )

        else:
            raise ValueError(f"Unknown tool: {name}")

        return {"result": result}

    except Exception as error:
        return {"error": str(error)}


async def execute_tool_call(call, index):

    name = call.name
    arguments = dict(call.args or {})

    call_id = call.id or f"tool_call_{index}"

    result = await execute_tool(name, arguments)

    print(f"\nTool call ID: {call_id}")
    print(f"Tool name: {name}")
    print(f"Arguments: {arguments}")
    print(f"Tool result: {json.dumps(result)}")

    return types.Part.from_function_response(
        name=name,
        response=result,
        id=call_id
    )


async def show_recovery(
    name,
    arguments,
    case_number,
    description
):

    result = await execute_tool(name, arguments)

    print(f"\nERROR CASE {case_number}: {description}")
    print(f"Tool name: {name}")
    print(f"Arguments: {arguments}")
    print(f"Tool result: {json.dumps(result)}")

    recovery_prompt = (
        "You are a customer support assistant.\n"
        "A tool execution returned the following result:\n"
        f"Tool: {name}\n"
        f"Arguments: {json.dumps(arguments)}\n"
        f"Result: {json.dumps(result)}\n\n"
        "Explain the error politely and ask the customer "
        "for corrected information if necessary."
    )

    response = await generate_with_retry(
        contents=recovery_prompt,
        config=types.GenerateContentConfig(
            temperature=0.2
        )
    )

    print("\nFINAL ASSISTANT MESSAGE:")
    print(response.text)


async def main():

    print("=" * 55)
    print("TASK 9 - PARALLEL TOOLS AND ERROR HANDLING")
    print("=" * 55)

    user_prompt = "Status of orders 1001 and 1002 and customer 5"

    print(f"\nUSER: {user_prompt}")

    response = await generate_with_retry(
        contents=(
            "You are a customer support assistant. "
            "Call get_order_status for order 1001, "
            "get_order_status for order 1002, and "
            "get_customer_details for customer 5. "
            "Request all three tool calls in the same response.\n"
            + user_prompt
        ),
        config=tool_config
    )

    calls = response.function_calls or []

    print(f"\nTool calls in one round: {len(calls)}")

    if not calls:
        print("Gemini did not request any tools.")
        print(response.text)
        return

    tool_results = await asyncio.gather(
        *[
            execute_tool_call(call, index)
            for index, call in enumerate(calls, start=1)
        ]
    )

    model_call_content = response.candidates[0].content

    tool_response_content = types.Content(
        role="user",
        parts=tool_results
    )

    final_response = await generate_with_retry(
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(
                        text=user_prompt
                    )
                ]
            ),
            model_call_content,
            tool_response_content
        ],
        config=types.GenerateContentConfig(
            temperature=0.2
        )
    )

    print("\nFINAL ASSISTANT RESPONSE:")
    print(final_response.text)

    print("\n" + "=" * 55)
    print("TESTING FOUR ERROR CASES")
    print("=" * 55)

    error_cases = [
        (
            "get_order_status",
            {"order_id": 9999},
            "Unknown order ID"
        ),
        (
            "get_order_status",
            {"order_id": "1001"},
            "Invalid argument type"
        ),
        (
            "get_unknown_tool",
            {"order_id": 1001},
            "Tool name does not exist"
        ),
        (
            "get_order_status",
            {},
            "Missing required argument"
        )
    ]

    for number, (name, arguments, description) in enumerate(
        error_cases,
        start=1
    ):

        try:

            await show_recovery(
                name,
                arguments,
                number,
                description
            )

        except Exception as error:

            print(f"\nERROR CASE {number} could not complete:")
            print(str(error))


if __name__ == "__main__":
    asyncio.run(main())
