"""
Run the backend with port from .env (set PORT=8001 if 8000 gives WinError 10013).
From app/backend: python run.py
"""
import uvicorn
from app.core.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=True,
    )
