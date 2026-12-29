# Task 7 – First Tool Call

## Objective
Implement function calling using the Gemini API and Python.

## Concepts Covered
- Tool schema and function declaration
- JSON schema parameters
- Tool calls and arguments
- Executing Python functions
- Sending tool responses back to the model
- Making a second LLM call for the final answer

## Implementation
Created a `get_weather(city)` function using a dictionary containing weather information for Chennai, Salem, and Bangalore.

Gemini receives the question "Is it raining in Chennai?" and selects the `get_weather` function. Python executes the function and sends its result back to Gemini to generate the final response.

## Expected Result
The model requests weather information for Chennai and returns the temperature and weather condition.

## Why the Model Does Not Execute the Function
The model generates a structured function call but does not execute local Python code itself. The application must execute the function and return its result to the model.

## Files
- `task7.py`
- `task7_output.txt`
- `.gitignore`