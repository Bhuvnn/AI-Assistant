from fastapi import APIRouter
from pydantic import BaseModel, ValidationError
from backend.services.ai_engine import generate_response
from backend.core.structure import AIResponse
from backend.services.conversations import add_user_message, add_assistant_message

router = APIRouter(prefix="/chat", tags=["Chat"])

class ChatRequest(BaseModel):
    message: str

@router.post("/")
def get_chat_reply(chat_request: ChatRequest):
    messages = add_user_message(chat_request.message)
    response_content = generate_response(messages)
    try:
        response = AIResponse.model_validate_json(response_content)
    except ValidationError:
        return {
            "error": "LLM returned invalid response."
        }
    add_assistant_message(response.response)
    return response
    