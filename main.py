from fastapi import FastAPI
from backend.api.routes import router as main_router
from backend.api.chat import router as chat_router
from backend.core.config import APP_NAME, APP_VERSION

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION
)
app.include_router(main_router)
app.include_router(chat_router)

