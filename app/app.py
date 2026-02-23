"""
PDF Data Extractor API - Application Entry Point

Request Flow:
    1. Request hits app.py (this file)
    2. Routes to routes/index.py (route aggregation)
    3. Routes to modules/[module]/routes.py (endpoint definitions)
    4. Calls modules/[module]/controller (request handling)
    5. Calls modules/[module]/service (business logic)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.config import Config
from app.routes.index import main_router

# Initialize configuration
Config.init_app()

# Initialize FastAPI app
app = FastAPI(
    title="PDF Data Extractor API",
    version=Config.VERSION,
    description="AI-powered document-agnostic PDF data extraction pipeline",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes from index
app.include_router(main_router)


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": Config.APP_NAME,
        "version": Config.VERSION,
        "status": "running",
        "message": "Welcome to PDF Data Extractor API"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": Config.VERSION
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
