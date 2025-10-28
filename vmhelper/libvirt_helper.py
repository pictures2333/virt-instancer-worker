import logging

import libvirt

from core.config import settings

logger = logging.getLogger("vmhelper")

def connect() -> libvirt.virConnect | None:
    try:
        qemu_url = settings.QEMU_URL
        conn = libvirt.open(qemu_url)
        if not conn:
            logger.error("Cannot connect to libvirt %s"%qemu_url)
            return None
    except Exception as e:
      logger.error("Error while connecting to libvirt %s : %s"%(qemu_url, str(e)))
      return None
    
    return conn

# create
def start_network(xml:str) -> str | None:
    # connect
    conn = connect()
    if conn is None:
        return "Cannot connect to libvirt"
    
    try:
        network = conn.networkDefineXML(xml)
        if network is None:
            conn.close()
            return "Cannot create VM net"
        
        network.create()
    except Exception as e:
        logger.error("Error while creating VM net : %s"%(str(e)))
        conn.close()
        return "Error while creating VM net"
    
    conn.close()
    return None

def start_vm(xml:str) -> str | None:
    # connect
    conn = connect()
    if conn is None:
        return "Cannot connect to libvirt"
    
    try:
        domain = conn.defineXML(xml)
        if domain is None:
            conn.close()
            return "Cannot create VM"
        domain.create()
    except Exception as e:
        logger.error("Error while creating VM : %s"%(str(e)))
        conn.close()
        return "Error while creating VM"
    
    conn.close()
    return None

# delete
def delete_network(network_uuid:str) -> str | None:
    # connect
    conn = connect()
    if conn is None:
        return "Cannot connect to libvirt"
    
    # find
    try:
        network = conn.networkLookupByName(network_uuid)
        if not network:
            logger.error("Trying to delete VM net %s but not found"%(network_uuid))
            conn.close()
            return "VM net %s not found"%(network_uuid)
    except Exception as e:
        logger.error("Error while deleting VM net : %s"%(str(e)))
        conn.close()
        return "Error while deleting VM net"
    
    # destory
    try:
        if network.isActive():
            network.destroy()
    except Exception as e:
        logger.error("Error while deleting VM net : %s"%(str(e)))
        # ignore exception and undefine the VM net
    
    # undefine
    try:
        network.undefine()
    except Exception as e:
        logger.error("Error while deleting VM net : %s"%(str(e)))
        conn.close()
        return "Error while deleting VM net"
    
    conn.close()
    return None

def delete_vm(vm_uuid:str) -> str | None:
    # connect
    conn = connect()
    if conn is None:
        return "Cannot connect to libvirt"
    
    # find
    try:
        domain = conn.lookupByName(vm_uuid)
        if not domain:
            logger.error("Trying to delete VM %s but not found"%(vm_uuid))
            conn.close()
            return "VM %s not found"%(vm_uuid)
    except Exception as e:
        logger.error("Error while deleting VM : %s"%(str(e)))
        conn.close()
        return "Error while deleting VM"
    
    # destory
    try:
        if domain.isActive():
            domain.destroy()
    except Exception as e:
        logger.error("Error while deleting VM : %s"%(str(e)))
        # ignore exception and undefine the VM
    
    # undefine
    try:
        domain.undefine()
    except Exception as e:
        logger.error("Error while deleting VM : %s"%(str(e)))
        conn.close()
        return "Error while deleting VM"
    
    conn.close()
    return None