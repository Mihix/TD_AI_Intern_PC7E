# AI Usage Log

## 1. AI Tools Used

### OpenAI ChatGPT

**Tool:** ChatGPT by OpenAI

**How I used it:**
- Helped me understand the assignment requirements.
- Guided me through setting up Python, llama.cpp, and the Qwen3 1.7B model.
- Helped me write and debug Python code for extracting property information.
- Explained how to convert square feet into square metres.
- Helped me understand JSON parsing, regular expressions, and token usage.
- Provided guidance on creating the project report and evaluating the model's output.

## 2. Example of an AI Mistake

During development, ChatGPT initially suggested using the `chat_template_kwargs` parameter in the `create_chat_completion()` function.

However, when I ran the program, Python returned an error:

`Llama.create_chat_completion() got an unexpected keyword argument 'chat_template_kwargs'`

I noticed that the parameter was not supported by my installed version of `llama-cpp-python`.

I shared the error message with ChatGPT, and it helped me identify the issue and remove the unsupported parameter. After that correction, the model loaded and processed advertisements successfully.

## 3. My Contribution

I used ChatGPT as a development assistant, but I was responsible for setting up the local environment, running the code, testing the model, checking the outputs, identifying errors, and completing the assignment.

The Qwen3 1.7B model was run locally using llama.cpp. ChatGPT was not used to generate the final extraction results.