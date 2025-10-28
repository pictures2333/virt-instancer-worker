from typing import Optional, List, Union
from datetime import datetime

from pydantic import BaseModel, ConfigDict

#from model.model import InstanceStatus

# data["config"]["files"]
class InstanceFile(BaseModel):
    name: str
    type: str

# data["config"]
class ChallengeConfig(BaseModel):
    files: List[InstanceFile]
    vm_xml_file: str
    network_xml_file: str
    vnc: bool
    alive_minutes: int

# data["network"]
class VNC(BaseModel):
    ip:str
    port:int
    passwd:str

class InstanceNetworkVM(BaseModel):
    mac_address:str
    ip:str
    vnc:Optional[VNC]=None

class InstanceNetwork(BaseModel):
    uuid: str
    brname: str
    ip: str
    netmask: str
    vm: InstanceNetworkVM

# data
class InstanceData(BaseModel):
    # from master
    vm_uuid: str
    expire_time: datetime
    
    # from config
    # 程式跟著變動
    config: ChallengeConfig
    
    # from instance
    network: Optional[InstanceNetwork]=None