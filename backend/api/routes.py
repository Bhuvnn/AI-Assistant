"""
backend/api/routes.py - System Health & Root Router

This module defines general system routes that are mounted on the main FastAPI application.
It provides a basic root health check endpoint to verify backend service operation.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def main():
    """
    Root endpoint for health checking and backend availability verification.
    
    Returns:
        dict: Status message confirming that the AI Assistant backend service is active.
    """
    return {"message": "Hello from ai-assistant!"}