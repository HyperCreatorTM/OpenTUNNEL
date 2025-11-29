import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.core.database import engine, Base, SessionLocal
from app.models import models
from app.core.config import settings
from app.core.security import get_password_hash
from app.api.routers import auth, users, agent

Base.metadata.create_all(bind=engine)

def create_admin_user():
    db = SessionLocal()
    if not db.query(models.User).filter(models.User.username == settings.ADMIN_USERNAME).first():
        admin_user = models.User(
            username=settings.ADMIN_USERNAME,
            password_hash=get_password_hash(settings.ADMIN_PASSWORD),
            is_superuser=True,
            is_active=True
        )
        db.add(admin_user)
        db.commit()
    db.close()

create_admin_user()

app = FastAPI(title="OpenTUNNEL API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(agent.router, prefix="/api/agent", tags=["agent"])

dashboard_path = "/opt/opentunnel/dashboard"

if os.path.exists(dashboard_path):
    app.mount("/assets", StaticFiles(directory=dashboard_path), name="assets")

    @app.get("/")
    async def read_index():
        return FileResponse(os.path.join(dashboard_path, "index.html"))

    @app.exception_handler(404)
    async def custom_404_handler(_, __):
        return FileResponse(os.path.join(dashboard_path, "index.html"))
