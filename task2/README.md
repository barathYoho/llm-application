# Task 2 - Streaming Responses

## Objective

The objective of this task is to understand the difference between normal API responses and streaming responses using the Google Gemini Python SDK.

## SDK Details

- SDK: google-genai
- Model: gemini-3.5-flash-lite
- Language: Python 3.13

## Implementation

The program performs two API calls using the same question.

1. Normal response: Receives the complete answer at once.
2. Streaming response: Receives and prints the answer in smaller chunks.

The program also measures response time, collects chunks, compares the answers and handles streaming errors.

## Results

| Measurement | Result |
|---|---:|
| Normal response time | 4.60 seconds |
| First streaming token | 0.84 seconds |
| Total streaming time | 2.99 seconds |
| Input tokens | 12 |
| Output tokens | 637 |
| Total tokens | 649 |

The two generated answers were different because the model generated separate responses for each request.

## Why Streaming Improves User Experience

1. Streaming displays the response gradually instead of waiting for the complete answer.
2. Users can start reading the answer immediately.
3. It reduces the perceived waiting time.
4. It makes AI applications feel faster and more interactive.

## Conclusion

The experiment showed that streaming responses can display content before the complete answer is ready.

The first streaming content arrived in 0.84 seconds, while the normal response took 4.60 seconds to complete.

This helped me understand streaming, chunk handling and time to first token.

## Note

This implementation uses Google Gemini SDK instead of OpenAI and Anthropic because OpenAI API credits were unavailable.