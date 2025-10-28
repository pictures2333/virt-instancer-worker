from typing import Optional, List
from datetime import datetime
import ipaddress
import json

from sqlalchemy.orm import Session
import sqlalchemy

from model.model import Instance
from schema import sche_instance

# read
def read(db:Session, vm_uuid:Optional[str]=None) -> List[Instance]:
    if not vm_uuid is None: # read by vm_uuid
        instances = db.query(Instance).where(Instance.vm_uuid==vm_uuid).limit(1).all()
    else: # read all instances
        instances = db.query(Instance).all()
        
    return instances

def read_all_mac_addresses(db:Session) -> List[int]:
    mac_addresses = db.query(Instance.mac_address).all()
    mac_addresses = [ _[0] for _ in mac_addresses ]
    return mac_addresses

def read_all_ip_addresses(db:Session) -> List[str]:
    subnets = db.query(Instance.subnet).all()
    subnets = [ _[0] for _ in subnets ]
    return subnets

# create
def create(db:Session, vm_uuid:str, expire_time:datetime,
           network_uuid:str, network_brname:str, subnet:ipaddress.IPv4Network, mac_address:int,
           data:sche_instance.InstanceData) -> int:
    instance = Instance(
        # vm
        vm_uuid=vm_uuid,
        expire_time=expire_time,
        # network
        network_uuid=network_uuid,
        network_brname=network_brname,
        subnet=str(subnet),
        mac_address=mac_address,
        # data
        data=data.model_dump_json()
    )
    
    try:
        db.add(instance)
        db.commit()
    except Exception as e:
        #print(str(e))
        db.rollback()
        return 1
    
    return 0

# delete
def delete(db:Session, vm_uuid:str) -> int:
    try:
        stmt = sqlalchemy.delete(Instance).where(Instance.vm_uuid == vm_uuid)
        db.execute(stmt)
        db.commit()
    except:
        db.rollback()
        return 1
    
    return 0