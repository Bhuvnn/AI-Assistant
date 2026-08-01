from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def main():
    return {"message": "Hello from ai-assistant!"}