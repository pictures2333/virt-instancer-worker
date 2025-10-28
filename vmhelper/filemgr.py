from typing import List
import os
import shutil
import pathlib
import grp
import logging

from core.config import settings
from schema.sche_instance import InstanceFile

logger = logging.getLogger("vmhelper")

# create
def mustcreate(path:str) -> int:
    # check libvirt group
    try:
        libvirt_grp = grp.getgrnam(settings.LIBVIRT_GROUP)
    except KeyError:
        logger.error("mustcreate: Group %s not found"%settings.LIBVIRT_GROUP)
        return 1
    
    # create folder
    try:
        if not(os.path.exists(path) and os.path.isdir(path)):
            os.mkdir(path)
        
        os.chown(path, os.getuid(), libvirt_grp.gr_gid)
        os.chmod(path, 0o770)
    except:
        logger.error("mustcreate: Error while creating directory %s"%path)
        return 1
    
    return 0

def mustcreate_tmpdir() -> int:
    path = settings.TMPDIR + "/file"
    return mustcreate(path)

def create_vm_file_dir(vm_uuid:str) -> int:
    path = settings.TMPDIR + f"/file/{vm_uuid}"
    return mustcreate(path)

def copy_vm_file_to_dir(vm_uuid:str, files:List[InstanceFile]) -> int:
    dir_path = settings.TMPDIR + f"/file/{vm_uuid}"
    
    for f in files:
        path = pathlib.Path(f.name)
        
        # check
        if not(path.exists() and path.is_file()):
            return 1
        
        # copy
        src = path.absolute()
        dst = dir_path + "/" + path.name
        try:
            shutil.copy(src, dst)
            os.chmod(dst, 0o770)
        except:
            logger.error("copy_vm_file_to_dir: Error while copying file %s to %s"%(src, dst))
            return 1
        
    return 0

# delete
def mustdelete(path:str) -> int:
    try:
        if os.path.exists(path):
            if os.path.isfile(path):
                os.remove(path)
            elif os.path.isdir(path):
                shutil.rmtree(path)
    except Exception as e:
        logger.error("mustdelete: Error while deleting %s"%(path))
        return 1
    
    return 0

def delete_vm_file_dir(vm_uuid:str) -> int:
    path = settings.TMPDIR + f"/file/{vm_uuid}"
    return mustdelete(path)