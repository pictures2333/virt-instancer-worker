import threading

lock_list_lock = threading.Lock()
lock_list = {
    
}

def lock(vm_uuid:str) -> bool:
    success = False
    
    lock_list_lock.acquire()
    
    # no lock -> create one
    if lock_list.get(vm_uuid) is None:
        lock_list[vm_uuid] = threading.Lock()

    # lock
    if lock_list[vm_uuid].acquire(blocking=False):
        success = True
    
    lock_list_lock.release()
    
    return success

def unlock(vm_uuid:str) -> bool:
    success = True
    
    lock_list_lock.acquire()
    
    if lock_list.get(vm_uuid) is None: # no lock for the vm
        success = False
    
    if success:
        # unlock and delete
        lock_list[vm_uuid].release()
        del lock_list[vm_uuid]
    
    lock_list_lock.release()
    
    return success