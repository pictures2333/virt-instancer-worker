from typing import List
import ipaddress

from sqlalchemy.orm import Session

from crud import crud_instancer, crud_port
from core.config import settings

# mac
def get_avaliable_mac_address(db:Session) -> int | None:
    """
    獲取尚未被使用的 MAC address
    """
    used_mac_address = crud_instancer.read_all_mac_addresses(db)
    for mac in range(2**24):
        if mac not in used_mac_address: # found
            return mac
    
    # not found
    return None

def mac_int_to_str(mac_address:int) -> str:
    hex_str = f"{mac_address:06x}"
    mac_str = ':'.join(hex_str[i:i+2] for i in range(0, 6, 2))
    return settings.MAC_ADDRESS_PREFIX + ":" + mac_str
        
# ipv4
def generate_subnets(base_network:str, subnet_prefix:int):
    """
    從 base_network 中生成所有 /subnet_prefix 子網
    返回 IPv4Network 物件列表
    """
    network = ipaddress.IPv4Network(base_network)
    subnets = list(network.subnets(new_prefix=subnet_prefix))
    return subnets

all_subnets:List[ipaddress.IPv4Network] = generate_subnets(settings.IP_BASE_ADDRESS, settings.IP_SUBNET_PREFIX)

def get_avaliable_ip_subnets(db:Session) -> ipaddress.IPv4Network | None:
    """
    獲取尚未被使用的網段
    """
    used_subnets:List[ipaddress.IPv4Network] = [ ipaddress.IPv4Network(_) for _ in crud_instancer.read_all_ip_addresses(db) ]
    for subnet in all_subnets:
        if not (subnet in used_subnets):
            return subnet
    
    return None

# 我知道這裡寫的算法並不夠快
# 可是我 APCS 只有 43
# 我的腦子跟我的專案一樣野雞
# 所以等到發布之後再找人幫忙吧

# port
def get_avaliable_port(db:Session) -> int | None:
    """
    獲取尚未被使用的端口 (port)
    """
    used_ports:List[int] = [ _.port for _ in crud_port.read(db) ]
    for port in range(settings.PORT_MIN, settings.PORT_MAX+1):
        if not (port in used_ports):
            return port
        
    return None