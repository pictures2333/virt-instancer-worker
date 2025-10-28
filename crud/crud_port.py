from typing import List, Optional

from sqlalchemy.orm import Session
import sqlalchemy

from model.model import Port

# read
def read(db:Session) -> List[Port]:
    ports = db.query(Port).all()
    
    return ports

# create
def allocate(db:Session, vm_uuid:str, port:int) -> int:
    port = Port(vm_uuid=vm_uuid, port=port)
    
    try:
        db.add(port)
        db.commit()
    except:
        db.rollback()
        return 1
    
    return 0

# delete
def free(db:Session, port:int) -> int:
    try:
        stmt = sqlalchemy.delete(Port).where(Port.port == port)
        db.execute(stmt)
        db.commit()
    except:
        db.rollback()
        return 1
    
    return 0