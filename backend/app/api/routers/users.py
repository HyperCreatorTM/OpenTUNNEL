from fastapi import APIRouter, Depends, HTTPException, Body, Response
from sqlalchemy.orm import Session
from typing import List
from app.core import database, security, openvpn, config
from app.models import models
from app.schemas import schemas
from app.api.routers.auth import get_current_user

router = APIRouter()

@router.post("/", response_model=schemas.UserOut)
def create_user(
    user: schemas.UserCreate, 
    protocol: str = Body("udp", embed=True), 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(get_current_user)
):
    if db.query(models.User).filter(models.User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already registered")

    assigned_port = 1194
    
    try:
        client_cert, client_key, ca_cert, ta_key = openvpn.manager.generate_certificates(user.username)
        ovpn_content = openvpn.manager.create_ovpn_config(
            user.username,
            config.settings.SERVER_PUBLIC_IP,
            assigned_port,
            protocol,
            ca_cert,
            client_cert,
            client_key,
            ta_key
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    new_user = models.User(
        username=user.username,
        password_hash=security.get_password_hash(user.password),
        data_limit=user.data_limit,
        expire_date=user.expire_date,
        protocol=protocol,
        port=assigned_port,
        server_ip=config.settings.SERVER_PUBLIC_IP,
        client_cert=client_cert,
        client_key=client_key,
        ovpn_config=ovpn_content
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.get("/{username}/ovpn")
def download_ovpn(username: str, db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user or not user.ovpn_config:
        raise HTTPException(status_code=404, detail="Config not found")
    
    return Response(
        content=user.ovpn_config,
        media_type="application/x-openvpn-profile",
        headers={"Content-Disposition": f"attachment; filename={user.username}.ovpn"}
    )
    
@router.get("/", response_model=List[schemas.UserOut])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_user)):
    users = db.query(models.User).offset(skip).limit(limit).all()
    return users

@router.delete("/{username}")
def delete_user(username: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_user)):
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    try:
        openvpn.manager.revoke_user(username)
    except Exception:
        pass
    
    db.delete(user)
    db.commit()
    return {"ok": True}
