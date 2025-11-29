import secrets
import string
from sqlalchemy.orm import Session
from app.models import models

def generate_connection_password(length=16):
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def find_available_port(db: Session, protocol: str):
    # Port ranges based on protocol
    ranges = {
        "tcp": (10000, 20000),
        "ws": (20001, 30000),
        "udp": (30001, 40000)
    }
    
    start, end = ranges.get(protocol, (40000, 50000))
    used_ports = db.query(models.User.port).filter(models.User.port != None).all()
    used_ports = {p[0] for p in used_ports}

    for port in range(start, end):
        if port not in used_ports:
            return port
    
    raise Exception("No available ports for this protocol")
