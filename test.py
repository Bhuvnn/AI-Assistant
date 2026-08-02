"""
test.py - Local LLM Streaming Benchmark Script

This is an isolated test script used for manually testing and benchmarking the local Ollama LLM integration.
It directly invokes the local model ('llama3.2:3b-instruct-q4_K_M') with streaming enabled to verify
model availability, output quality, and token generation speed on the host system without running the full API server.
"""

import time
from ollama import chat

# Benchmark start time recording
start_time = time.time()

# Request streaming completion directly from the local Ollama instance
stream = chat(
    model='llama3.2:3b-instruct-q4_K_M',
    messages=[{'role': 'user', 'content': 'Why is the sky blue?'}],
    stream=True,
)

# Render stream tokens live to stdout as they arrive
for chunk in stream:
    print(chunk['message']['content'], end='', flush=True)

# Calculate total execution duration
time_taken = time.time() - start_time
print(f"\nTime taken for the chat response: {time_taken:.2f} seconds")