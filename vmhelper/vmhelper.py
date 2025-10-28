from typing import Tuple
import ipaddress
import pathlib
import uuid
import logging
import hashlib
import os

from sqlalchemy.orm import Session
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from jinja2.sandbox import SandboxedEnvironment

from vmhelper import lock
from vmhelper import filemgr
from vmhelper import libvirt_helper
from vmhelper.netres import get_avaliable_ip_subnets, get_avaliable_mac_address, mac_int_to_str, get_avaliable_port
from vmhelper import lock
from core.config import settings
from crud import crud_instancer, crud_port
from model import model
from schema.sche_instance import InstanceData, InstanceNetwork, InstanceNetworkVM, VNC

# init logger
logger = logging.getLogger("vmhelper")
logger.setLevel(logging.DEBUG)
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
ch.setFormatter(formatter)
logger.addHandler(ch)

class TrackStatus:
    write_db = False
    
    file_dir = False
    
    vm_net = False
    vm = False

# 生成 xml file
def xml_file_processor(data:InstanceData, path:str) -> Tuple[str, int]:
    try:
        xml_file = pathlib.Path(path)
        
        # check
        if not (xml_file.exists() and xml_file.is_file()):
            return "xml_file %s not found or it isn't a file" %(path), 1

        # render template
        env = SandboxedEnvironment( # sandbox -> 降低SSTI的影響範圍
            loader=FileSystemLoader(xml_file.parent), 
            autoescape=True # auto escape -> prevent xss
        )
        env.undefined = StrictUndefined

        template = env.get_template(xml_file.name)
        data_dict:dict = data.model_dump()
        rendered = template.render(data_dict)
        
        return rendered, 0 # success
    except Exception as e:
        logger.error("xml_file_processor: exception : %s"%(str(e)))
        return f"Exception : {str(e)}", 1

# 尚未完成實做
def rollback(db:Session, data:InstanceData, status:TrackStatus):
    vm_uuid = data.vm_uuid
    
    # rollback 應該要反著創建的順序去做
    
    if status.vm:
        err = libvirt_helper.delete_vm(vm_uuid)
        
    # 創建 VM net 失敗
    if status.vm_net:
        err = libvirt_helper.delete_network(data.network.uuid)
    
    # 複製檔案失敗
    # 創建暫存資料夾失敗
    if status.file_dir:
        err = filemgr.delete_vm_file_dir(vm_uuid)
    
    # 刪除資料庫紀錄
    # 刪除資料庫 port 紀錄 (Foreign key 設定 CASCADE 讓資料庫自己刪除)
    if status.write_db:
        err = crud_instancer.delete(db, vm_uuid)


def create(db:Session, data:InstanceData) -> Tuple[InstanceData | None, str | None]:
    status = TrackStatus()
    vm_uuid = data.vm_uuid
    
    # lock
    #print("fetch lock")
    if not lock.lock(vm_uuid):
        return None, "Can't acquire lock"
    
    errmsg = None
    try:
        #print("get mac and ip")
        # get mac and ip
        mac_address:int = get_avaliable_mac_address(db)
        subnet:ipaddress.IPv4Network = get_avaliable_ip_subnets(db)
        if mac_address is None or subnet is None:
            errmsg = "No avaliable MAC address or IP address"
            return None, errmsg
        
        #print("get network uuid (name) and brname")
        # get network uuid (name) and brname
        network_uuid = str(uuid.uuid4())
        network_brname = "vnet" + network_uuid[:8]
        
        # vnc : get port
        if data.config.vnc:
            vnc_port = get_avaliable_port(db)
            if vnc_port is None:
                errmsg = "No avaliable ports"
                return None, errmsg
            vnc_passwd = hashlib.sha256(os.urandom(16)).hexdigest()[:8]
        
        #print("write data")
        # data
        subnet_hosts = subnet.hosts()
        data.network = InstanceNetwork(
            uuid=network_uuid,
            brname=network_brname,
            ip=str(next(subnet_hosts)),
            netmask=str(subnet.netmask),
            vm=InstanceNetworkVM(
                mac_address=mac_int_to_str(mac_address),
                ip=str(next(subnet_hosts))
            ),
        )
        
        if data.config.vnc:
            data.network.vm.vnc=VNC(
                ip=settings.VNC_LISTEN_HOST,
                port=vnc_port,
                passwd=vnc_passwd
            )

        #print("write db")
        # write db
        status.write_db = True
        err = crud_instancer.create(db, vm_uuid, data.expire_time,
                                    network_uuid, network_brname, subnet, mac_address,
                                    data)
        if err:
            errmsg = "Fail to create a record (db)"
            return None, errmsg
        
        if data.config.vnc:
            err = crud_port.allocate(db, vm_uuid, vnc_port)
            if err:
                errmsg = "Fail to allocate a port (db)"
                return None, errmsg

        #print("mkdir")
        # mkdir and copy
        err = filemgr.mustcreate_tmpdir() # TMPDIR/file
        if err:
            errmsg = f"Can not create directory {settings.TMPDIR}/file"
            return None, errmsg

        status.file_dir = True
        err = filemgr.create_vm_file_dir(vm_uuid) # TMPDIR/file/<uuid>
        if err:
            errmsg = f"Can not create directory {settings.TMPDIR}/file/{vm_uuid}"
            return None, errmsg

        #print("copy")
        # copy file
        files = data.config.files
        err = filemgr.copy_vm_file_to_dir(vm_uuid, files)
        if err:
            errmsg = f"Error while copying files"
            return None, errmsg

        #print("render xml file (vm)")
        # render xml file (vm)
        vm_xml, err = xml_file_processor(data, data.config.vm_xml_file)
        if err:
            errmsg = "Error while generating VM XML file : %s"%(vm_xml)
            return None, errmsg
        
        #print("render xml file (network)")
        # render xml file (network)
        network_xml, err = xml_file_processor(data, data.config.network_xml_file)
        if err:
            errmsg = "Error while generating Network XML file : %s"%(network_xml)
            return None, errmsg
        
        #print("vm net : link start")
        # vm net : link start
        status.vm_net = True
        errmsg = libvirt_helper.start_network(network_xml)
        if errmsg:
            return None, errmsg
        
        #print("vm : link start")
        # vm : link start
        status.vm = True
        errmsg = libvirt_helper.start_vm(vm_xml)
        if errmsg:
            return None, errmsg
        
        # nftables
        # 還沒寫好
    except:
        logger.debug("轉換失敗", exc_info=True)
        raise
    finally:
        # rollback and unlock
        if not (errmsg is None): # err -> rollback
            rollback(db, data, status)
        lock.unlock(vm_uuid)
        
        # return
        if not (errmsg is None):
            return None, errmsg
        else:
            return data, None


def delete(db:Session, vm_uuid:str) -> str | None:
    # 抓不到鎖 -> vm creating or deleting
    # 抓到鎖，抓不到 db -> 根本沒這台 vm
    # db 有紀錄，但 vm 還沒 create 完成 -> 也抓不到鎖
    
    # lock
    if not lock.lock(vm_uuid):
        return "Can't acquire lock"
    
    errmsg = ""
    try:
        # read db
        instances = crud_instancer.read(db, vm_uuid)
        if len(instances) <= 0:
            return "Instance %s not found"%(vm_uuid)
        instance: model.Instance = instances[0]
        
        # delete vm
        err = libvirt_helper.delete_vm(vm_uuid)
        if not (err is None):
            logger.error("Error while deleting VM : %s"%(err))
            errmsg += err + " / "
            # ignore exception and delete VM net
        
        # delete vm net
        err = libvirt_helper.delete_network(instance.network_uuid)
        if not (err is None):
            logger.error("Error while delete VM net : %s"%(err))
            errmsg += err + " / "
            # ignore exception and delete files
        
        # delete files
        err = filemgr.delete_vm_file_dir(vm_uuid)
        if err:
            logger.error("Error while delete files : %s"%(vm_uuid))
            errmsg += "Error while deleting files : %s / "%(vm_uuid)
            # ignore exception and delete files
        
        # delete db record
        # free ports (foreign key CASCADE)
        err = crud_instancer.delete(db, vm_uuid)
        if err:
            errmsg += "Error while deleting record (%s) / "%(vm_uuid)
        
        # done
        if len(errmsg) <= 0:
            return None
        else:
            return errmsg
    finally:
        lock.unlock(vm_uuid)