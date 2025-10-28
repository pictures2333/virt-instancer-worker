import uuid
#import logging

from sqlalchemy.orm import Session

from vmhelper import vmhelper
from database.session import get_db
from schema.sche_instance import InstanceData, InstanceFile, ChallengeConfig

from datetime import datetime

#db:Session = next(get_db())

fake_data:InstanceData = InstanceData(
    # data from master
    vm_uuid="8b968341-c5c1-460a-8194-512786b51e57",
    expire_time=datetime.now(),
    # config from master
    config=ChallengeConfig(
        files=[
            InstanceFile(
                name="/challenge/archlinux-2025.10.01-x86_64.iso",
                type="raw"
            )
        ],
        vm_xml_file="/home/arch/Instancer-worker/challenge/challenge.xml",
        network_xml_file="/home/arch/Instancer-worker/challenge/network.xml",
        vnc=True,
        alive_minutes=-1
    ),
    # defined by instance
    network=None
)

print(fake_data.model_dump())

with get_db() as db:
    #vm_data, errmsg = vmhelper.create(db, fake_data)
    #print(vm_data.model_dump())
    
    errmsg = vmhelper.delete(db, "b34de3f3-686c-4be9-94c8-706ade1bb9ae")
    print(errmsg)

#errmsg = vmhelper.delete(db, "8b968341-c5c1-460a-8194-512786b51e57")
#print(errmsg)