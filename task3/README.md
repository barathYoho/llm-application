# Task 3 – Streaming Endpoint

## Objective
The objective of this task is to create a FastAPI streaming endpoint that sends AI-generated responses gradually to the browser using Server-Sent Events (SSE).

## Technologies Used
- Python 3.13
- FastAPI
- Uvicorn
- Google Gemini API
- HTML, CSS and JavaScript
- Server-Sent Events (SSE)

## Implementation

Created a FastAPI application with a POST endpoint:

`/chat/stream`

The endpoint accepts a user message and generates a response using the Gemini API.

The response is sent to the browser in small chunks using `StreamingResponse` with the `text/event-stream` media type.

Each chunk is formatted as an SSE event:

`data: {"text": "response chunk"}`

After successful completion, the server sends:

`data: [DONE]`

The frontend uses JavaScript Fetch API and a stream reader to display the response gradually.

## Testing

The application was tested using a web browser at:

`http://127.0.0.1:8000`

A question was entered into the chat interface, and the AI response appeared progressively.

The stream completed successfully and displayed:

`[Response completed]`

The endpoint was also designed to handle client disconnections and streaming errors.

## Screenshot

The screenshot below shows the Gemini Streaming Chat application and its generated response.

![Task 3 Streaming Output](task3_screenshot.png)

## Note

The original task mentioned OpenAI and Anthropic. Due to OpenAI API credit limitations, Google Gemini was used as the AI provider for this implementation.

## Conclusion

Successfully implemented a FastAPI streaming endpoint using Server-Sent Events. The application generates AI responses and displays them progressively in the browser.