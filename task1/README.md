
# Task 1 - Google Gemini SDK Calls

## Objective

The objective of this task is to use the Google Gemini
Python SDK to send questions to an AI model and retrieve
answers along with token usage information.

## SDK Details

- SDK: google-genai
- Model: gemini-3.5-flash-lite
- Programming language: Python 3.13
- Environment variables: python-dotenv

## Questions Tested

1. What is machine learning? Explain in simple words.
2. What are the main differences between AI and deep learning?
3. Why is Python commonly used in data science?

## Gemini Request and Response Format

| Feature | Gemini SDK |
| Python package | google-genai |
| Client | genai.Client() |
| API method | client.models.generate_content() |
| Model parameter | model |
| Input parameter | contents |
| System instruction | config.system_instruction |
| Temperature | config.temperature |
| Maximum output | config.max_output_tokens |
| Response text | response.text |
| Input token usage | usage_metadata.prompt_token_count |
| Output token usage | usage_metadata.candidates_token_count |
| Total token usage | usage_metadata.total_token_count |

## Conclusion

The Google Gemini Python SDK makes it easy to
integrate generative AI into Python applications.

The program successfully sends three questions to Gemini
and retrieves answers, model information and token usage.

The experiment helped understand how to create an API
client, send prompts and process the response.
