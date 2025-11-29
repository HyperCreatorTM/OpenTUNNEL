from fastapi import APIRouter, Depends, HTTPException, Header, Body
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Dict
from app.core import database, config
from app.models import models

router = APIRouter()

def verify_agent_token(x_agent_token: str = Header(...)):
    if x_agent_token != config.settings.AGENT_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid Agent Token")

@router.get("/users", dependencies=[Depends(verify_agent_token)])
def get_users_config(db: Session = Depends(database.get_db)):
    # Fetch active users, handle expiration logic in DB update cycle mainly
    users = db.query(models.User).filter(models.User.is_active == True).all()
    
    response = []
    for user in users:
        # Check expiry and limits
        expired = user.expire_date and user.expire_date < datetime.now()
        limit_reached = user.data_limit > 0 and user.data_used >= user.data_limit

        if expired or limit_reached:
            user.is_active = False # Disable in DB
            user.status = "expired" if expired else "limit_exceeded"
            db.commit()
            continue # Do not send to agent

        response.append({
            "username": user.username,
            "connection_password": user.connection_password,
            "port": user.port,
            "protocol": user.protocol,
            "data_limit": user.data_limit,
            "data_used": user.data_used
        })
    return response

@router.post("/report", dependencies=[Depends(verify_agent_token)])
def report_usage(usage: Dict[str, int] = Body(..., embed=True), db: Session = Depends(database.get_db)):
    for username, bytes_used in usage.items():
        user = db.query(models.User).filter(models.User.username == username).first()
        if user:
            user.data_used = user.data_used + bytes_used
    db.commit()
    return {"status": "ok"}
