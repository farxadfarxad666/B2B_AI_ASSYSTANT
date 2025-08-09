"""
AI Data Analyst Assistant - FastAPI Backend

This is the main FastAPI application for the AI Data Analyst Assistant.
Currently contains empty structure ready for implementation.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Initialize FastAPI app
app = FastAPI(
    title="AI Data Analyst Assistant",
    description="Backend API for AI-powered data analysis and insights",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {"message": "AI Data Analyst Assistant API", "status": "ready"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

# TODO: Add additional endpoints for:
# - Database connections
# - Query processing
# - AI/LLM integration
# - Authentication
# - Data analysis
# - Report generation