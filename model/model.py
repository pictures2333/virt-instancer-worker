from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, CheckConstraint, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class Instance(Base):
    __tablename__ = "instances"
    
    # index
    id = Column(Integer, primary_key=True, index=True, autoincrement=True, nullable=False, unique=True)
    
    # vm (from master)
    vm_uuid = Column(String, nullable=False, unique=True)
    expire_time = Column(DateTime, nullable=False)
    
    # network
    # bridge = subnet[1]
    # vm (dhcp start - end) = subnet[2]
    network_uuid = Column(String, nullable=False, unique=True)
    network_brname = Column(String, nullable=False, unique=True)
    subnet = Column(String, nullable=False, unique=True) # ip/cidr
    mac_address = Column(Integer, nullable=False, unique=True) # 數字，只存放後三位
    vm_ports = relationship("Port", back_populates="vm")
    
    # other data - json
    data = Column(String, nullable=False)
    
class Port(Base):
    __tablename__ = "ports"
    
    # index
    id = Column(Integer, primary_key=True, index=True, autoincrement=True, nullable=False, unique=True)
    
    # attrbutes
    vm = relationship("Instance", back_populates="vm_ports")
    vm_uuid = Column(String, ForeignKey("instances.vm_uuid", ondelete="CASCADE"), nullable=False)
    port = Column(Integer, CheckConstraint("0<port AND port<=65535"), nullable=False, unique=True)