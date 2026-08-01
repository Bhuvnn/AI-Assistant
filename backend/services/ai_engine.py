from langchain.chat_models.base import init_chat_model
from langchain_core.messages import SystemMessage 

from backend.core.config import LOCAL_MODEL_NAME, CLOUD_MODEL_NAME, LOCAL_MODEL_PROVIDER, CLOUD_MODEL_PROVIDER, API_KEY, SYSTEM_PROMPT


cloud_model = init_chat_model(
    model=CLOUD_MODEL_NAME,
    model_provider=CLOUD_MODEL_PROVIDER,
    api_key=API_KEY,
)

local_model = init_chat_model(
    model=LOCAL_MODEL_NAME,
    model_provider=LOCAL_MODEL_PROVIDER,
)


def construct_messages(history: list):
    return [ SystemMessage(content=SYSTEM_PROMPT),
        *history,
    ]


def generate_response(history: list):
    messages = construct_messages(history)

    try:
        stream = cloud_model.stream(messages)
    except Exception as e:
        print(f"Cloud model failed: {e}")
        print("Switching to local model...")

        stream = local_model.stream(messages)

    response = ""

    for chunk in stream:
        if chunk.content:
            print(chunk.content, end="", flush=True)
            response += chunk.content

    return response
