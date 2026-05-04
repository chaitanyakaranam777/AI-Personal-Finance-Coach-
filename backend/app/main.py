from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import auth, finance, chat
from .core.database import Base, engine

# Create tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="FinCoach AI API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,    prefix="/api/auth",    tags=["Auth"])
app.include_router(finance.router, prefix="/api/finance", tags=["Finance"])
app.include_router(chat.router,    prefix="/api/chat",    tags=["AI Chat"])

@app.get("/")
async def root():
    return {"status": "ok", "service": "FinCoach AI API"}

@app.get("/health")
async def health():
    return {"status": "healthy"}
