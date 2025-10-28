from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL:str
    
    RABBITMQ_URL:str
    RABBITMQ_WORKER_QUEUE:str
    RABBITMQ_TTL:int
    RABBITMQ_CONSUMER_NUMBER:int
    
    TMPDIR:str
    LIBVIRT_GROUP:str
    QEMU_URL:str
    
    MAC_ADDRESS_PREFIX:str
    IP_BASE_ADDRESS:str
    IP_SUBNET_PREFIX:int
    
    VNC_LISTEN_HOST:str
    PORT_MIN:int
    PORT_MAX:int
    
    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()