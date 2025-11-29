from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "OpenTUNNEL-VPN"
    API_V1_STR: str = "/api"
    SECRET_KEY: str = "CHANGE_THIS_SECRET_KEY_TO_A_POWERFUL_STRING"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = "sqlite:///./opentunnel.db"
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"
    AGENT_TOKEN: str = "SECRET_AGENT_TOKEN_123456"
    
    SERVER_PUBLIC_IP: str = "127.0.0.1" 
    EASYRSA_PATH: str = "/etc/openvpn/easy-rsa"
    OPENVPN_CA_PATH: str = "/etc/openvpn/easy-rsa/pki/ca.crt"

    class Config:
        case_sensitive = True

settings = Settings()
