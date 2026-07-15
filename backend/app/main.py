from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import auth_router, career_router

# Assignment-scope simplicity: create tables directly from the models on
# startup instead of wiring up Alembic migrations. Fine for a single flat
# schema like this; would switch to real migrations for production.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Career Navigator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(career_router.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
