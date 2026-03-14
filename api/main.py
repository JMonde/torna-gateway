"""Main FastAPI application."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi
import time
import logging

from api.core.config import settings
from api.core.database import init_db, close_db
from api.core.exceptions import APIException
from api.routes import (
    auth_router,
    api_keys_router,
    chat_router,
    embeddings_router,
    models_router,
    documents_router,
    rag_router,
    usage_router,
    billing_router,
    health_router,
)

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting Torna Gateway...")
    
    # Initialize database
    await init_db()
    logger.info("Database initialized")
    
    # Start mock services
    if settings.MOCK_DB:
        from api.services.mock_queue import mock_queue_service
        from api.services.mock_gpu_workers import mock_gpu_worker_service
        
        await mock_queue_service.start()
        await mock_gpu_worker_service.start()
        logger.info("Mock services started")
    
    logger.info(f"{settings.APP_NAME} started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Torna Gateway...")
    
    # Stop mock services
    if settings.MOCK_DB:
        from api.services.mock_queue import mock_queue_service
        from api.services.mock_gpu_workers import mock_gpu_worker_service
        
        await mock_queue_service.stop()
        await mock_gpu_worker_service.stop()
    
    # Close database
    await close_db()
    
    logger.info("Torna Gateway shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="""
## Production LLM Inference Platform

Torna Gateway is a production-grade LLM inference platform with:

### Features
- **Authentication**: JWT-based auth with API key support
- **Chat Completions**: OpenAI-compatible API with streaming
- **Embeddings**: Generate vector embeddings
- **RAG**: Retrieval-Augmented Generation with vector search
- **Usage Tracking**: Token accounting and cost tracking
- **Rate Limiting**: Token bucket algorithm
- **Multiple Models**: Support for various LLM providers

### API Endpoints
- `/docs` - Swagger UI documentation
- `/redoc` - ReDoc documentation
- `/health` - Health check
- `/metrics` - Prometheus metrics
    """,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests."""
    start_time = time.time()
    
    response = await call_next(request)
    
    duration = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Duration: {duration:.3f}s"
    )
    
    return response


# Exception handler
@app.exception_handler(APIException)
async def api_exception_handler(request: Request, exc: APIException):
    """Handle API exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": exc.error_type,
                "message": exc.message,
                **(exc.details if exc.details else {}),
            }
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unhandled exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": "internal_error",
                "message": "An internal error occurred",
            }
        },
    )


# Include routers
app.include_router(auth_router)
app.include_router(api_keys_router)
app.include_router(chat_router)
app.include_router(embeddings_router)
app.include_router(models_router)
app.include_router(documents_router)
app.include_router(rag_router)
app.include_router(usage_router)
app.include_router(billing_router)
app.include_router(health_router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


# Custom OpenAPI schema
def custom_openapi():
    """Generate custom OpenAPI schema."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version="0.1.0",
        description="Production LLM Inference Platform",
        routes=app.routes,
    )
    
    # Add security schemes
    openapi_schema["components"]["securitySchemes"] = {
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "API Key authentication",
        },
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token authentication",
        },
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
