import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key is missing from .env")
client = genai.Client(api_key=api_key)
MODEL = "gemini-3.5-flash-lite"

weather_data = {
    "Chennai": {
        "temperature": 31,
        "condition": "light rain"
    },
    "Salem": {
        "temperature": 29,
        "condition": "cloudy"
    },
    "Bangalore": {
        "temperature": 24,
        "condition": "partly cloudy"
    }
}

def get_weather(city):
    city = city.strip().title()
    if city in weather_data:
        return {
            "city": city,
            **weather_data[city]
        }
    return {
        "city": city,
        "message": "Weather data not available"
    }

weather_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_weather",
            description="Get the weather information for a city.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "city": types.Schema(
                        type=types.Type.STRING,
                        description="The name of the city"
                    )
                },
                required=["city"]
            )
        )
    ]
)
question = "Is it raining in Chennai?"

first_config = types.GenerateContentConfig(
    tools=[weather_tool],
    tool_config=types.ToolConfig(
        function_calling_config=types.FunctionCallingConfig(
            mode="ANY"
        )
    )
)

try:
    response = client.models.generate_content(
        model=MODEL,
        contents=question,
        config=first_config
    )
    function_call = None

    for part in response.candidates[0].content.parts:
        if part.function_call:
            function_call = part.function_call
            break

    if function_call:
        function_name = function_call.name
        arguments = dict(function_call.args)

        print(
            f"Tool requested: {function_name}({arguments})"
        )
        if function_name == "get_weather":
            result = get_weather(**arguments)

            function_response = types.Part.from_function_response(
                name=function_name,
                response={"result": result}
            )

            conversation = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=question)]
                ),
                response.candidates[0].content,
                types.Content(
                    role="user",
                    parts=[function_response]
                )
            ]

            final_response = client.models.generate_content(
                model=MODEL,
                contents=conversation
            )

            print("\nFinal:")
            print(final_response.text)

        else:
            print("Unknown function requested.")

    else:
        print("No tool call was returned by the model.")
        print(response.text)

except Exception as e:
    print(f"Error: {e}")
finally:
    client.close()
