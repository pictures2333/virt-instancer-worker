from typing import Dict, Any
import threading
import logging
import json
import time

import pika

from database.session import get_db
from schema import sche_general, sche_task, sche_instance
from core.config import settings
from vmhelper import vmhelper

# variables
RESPONSE_QUEUE = "responses"

# init logger
logger = logging.getLogger("rabbitmq-worker")
logger.setLevel(logging.DEBUG)
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
ch.setFormatter(formatter)
logger.addHandler(ch)

# app
def response_success(method, task: sche_task.Task, res_body:Dict[str, Any]):
    task.status = sche_task.TaskStatus.SUCCESS
    task.res_body = res_body
    
    task_json = task.model_dump_json().encode()
    
    channel.basic_publish(exchange="",
                     routing_key=RESPONSE_QUEUE,
                     body=task_json)

def response_fail(method, task: sche_task.Task, reason:str):
    err = sche_general.Error(reason=reason)
    
    task.status = sche_task.TaskStatus.FAIL
    task.res_body = err.model_dump()
    
    task_json = task.model_dump_json().encode()
    
    channel.basic_publish(exchange="",
                     routing_key=RESPONSE_QUEUE,
                     body=task_json)

def response_reject(method):
    channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)

def callback(ch, method, properties, body:bytes):
    # get task
    try:
        body_dict = json.loads(body)
        
        task = sche_task.Task(**body_dict)
        task_info = task.task_info
    except Exception as e:
        # data error -> reject
        response_reject(method)
        return
    
    # process task
    if task_info == sche_task.TaskInfo.CreateInstance:
        try:
            req_body = sche_instance.InstanceData(**task.req_body)
        except Exception as e:
            # data error -> reject
            response_reject(method)
            return
        
        #channel.basic_ack(method.delivery_tag)
        logger.info(f"Get task: {task_info} (vm_uuid={req_body.vm_uuid})")
        
        try:
            with get_db() as db:
                vm_data, errmsg = vmhelper.create(db, req_body)
            
            # response
            if not (errmsg is None):
                response_fail(method, task, errmsg)
            else:
                response_success(method, task, vm_data.model_dump())
        except Exception as e:
            response_fail(method, task, "Error while processing the task")
            
        logger.info(f"Done task: {task_info} (vm_uuid={req_body.vm_uuid})")
        return
    elif task_info == sche_task.TaskInfo.DeleteInstance:
        vm_uuid = task.req_body.get("vm_uuid", None)
        if vm_uuid is None:
            # data error -> reject
            response_reject(method)
            return
        
        #channel.basic_ack(method.delivery_tag)
        logger.info(f"Get task: {task_info} (vm_uuid={vm_uuid})")
        
        try:
            with get_db() as db:
                errmsg = vmhelper.delete(db, vm_uuid)
            
            # response
            if not (errmsg is None):
                response_fail(method, task, errmsg)
            else:
                response = {
                    "vm_uuid": vm_uuid,
                    "message": "done"
                }
                response_success(method, task, response)
        except Exception as e:
            response_fail(method, task, "Error while processing the task")
        
        logger.info(f"Done task: {task_info} (vm_uuid={vm_uuid})")
        return
    else: # invalid request
        response_reject(method)
        return


def app_main():
    global channel
    
    connection = pika.BlockingConnection(pika.ConnectionParameters(host='172.16.20.110', port=5672))
    channel = connection.channel()

    channel.queue_declare(queue=settings.RABBITMQ_WORKER_QUEUE, arguments={
        "x-message-ttl": settings.RABBITMQ_TTL * 1000,
        "x-dead-letter-exchange": "",
        "x-dead-letter-routing-key": RESPONSE_QUEUE
    })

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='worker01', on_message_callback=callback, auto_ack=True)

    logger.info("Waiting for messages...")
    channel.start_consuming()


if __name__ == '__main__':
    for i in range(settings.RABBITMQ_CONSUMER_NUMBER):
        t = threading.Thread(target=app_main)
        t.daemon = True
        t.start()
    while True:
        time.sleep(10)