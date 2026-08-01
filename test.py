from ollama import chat
import time

start_time = time.time()
stream = chat(
    model='llama3.2:3b-instruct-q4_K_M',
    messages=[{'role': 'user', 'content': 'Why is the sky blue?'}],
    stream=True, # <-- Enable this
)

for chunk in stream:
  print(chunk['message']['content'], end='', flush=True)

time_taken = time.time() - start_time
print(f"Time taken for the chat response: {time_taken:.2f} seconds")