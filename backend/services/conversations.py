from langchain_core.messages import HumanMessage, AIMessage

conversation_history=[]


def add_user_message(message: str):
    conversation_history.append(HumanMessage(content=message))
    return conversation_history

def add_assistant_message(response_content: str):
    conversation_history.append(AIMessage(content=response_content))
