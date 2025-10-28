from typing import Dict, Any, Optional
import enum

from pydantic import BaseModel

class TaskInfo(str, enum.Enum):
    CreateInstance = "request_create_instance"
    DeleteInstance = "request_delete_instance"
    
    #ResponseSuccess = "response_success"
    #ResponseFail = "response_fail"
    
class TaskStatus(str, enum.Enum):
    RUNNING = "running"
    
    SUCCESS = "success"
    FAIL = "fail"
    UNKNOWN = "unknown"

# database / 追蹤任務資訊 / 顯示任務資訊
# rabbitmq / 實際傳輸使用
class Task(BaseModel):
    id: int
    owner_id: int
    
    status:TaskStatus
    
    target_queue:str
    
    task_info: TaskInfo
    req_body:Dict[str, Any] # task arguments
    res_body:Optional[Dict[str, Any]] # return data