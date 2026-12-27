"""Entrypoint to launch the CampusIQ FastAPI backend server."""

import uvicorn

from app.config import BACKEND_HOST, BACKEND_PORT


if __name__ == "__main__":
    uvicorn.run(
        "app.backend:app",
        host=BACKEND_HOST,
        port=BACKEND_PORT,
        reload=False,
    )
