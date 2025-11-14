import math
from sys import stderr as __stderr, stdout as __stdout
# import bcrypt as __bcrypt
import os as __os
from uuid import uuid4 as __uuid4
from datetime import datetime as __dt


def read_and_assert(path: str):
    """Reads from path and asserts the result is not None.

    Args:
        path (str): Path to read from 

    Returns:
        Any: the contents of the file
    """
    ret = None
    with open(path, 'r') as fh:
        ret = fh.read()
    assert(ret is not None)
    return ret

def read_and_assert_global(name: str):
    res = __os.environ.get(name)
    assert(res)
    assert(not not res)
    
    print(f"name: {name}, res: {res}", file=__stderr)
    return res

# def get_hashed_password(password: str):
#     try:
#         return __bcrypt.hashpw(password, __bcrypt.gensalt())
#     except:
#         return None

# def check_password(plain_text_password, hashed_password):
#     try:
#         return __bcrypt.checkpw(plain_text_password, hashed_password)
#     except:
#         return False

def get_uuid() -> str:
    return str(__uuid4())


# ============================ TIMESTAMP OPERATIONS ============================

def timestamp_obj_to_str(entry: __dt, dt_format: str = None) -> str | None:
    if type(entry) != __dt:
        return None
    if dt_format is not None:
        return entry.strftime(dt_format)
    return str(entry)

def timestamp_int_to_obj(entry: int) -> __dt | None:
    if type(entry) != int:
        return None
    return __dt.fromtimestamp(entry)

def timestamp_int_to_str(entry: int, dt_format: str = None) -> str | None:
    if (dt_obj := timestamp_int_to_obj(entry)) is None:
        return None
    
    return timestamp_obj_to_str(dt_obj, dt_format)

def timestamp_str_to_obj(entry: str, dt_format: str = "%Y-%m-%d %H:%M:%S") -> __dt | None:
    try:
        return __dt.strptime(entry, dt_format)
    except Exception:
        return None

def timestamp_obj_to_int(entry: __dt, rounding_type: str = "round") -> int | None:
    if type(entry) != __dt:
        return None
    
    if rounding_type == "round":
        return round(entry.timestamp())
    if rounding_type == "floor":
        return math.floor(entry.timestamp())
    if rounding_type == "ceil":
        return math.ceil(entry.timestamp())
    return None

def timestamp_str_to_int(entry: __dt, dt_format: str = "%Y-%m-%d %H:%M:%S", rounding_type: str = "round") -> int | None:
    obj = timestamp_str_to_obj(entry, dt_format)
    if not obj:
        return None
    return timestamp_obj_to_int(obj, rounding_type)


def get_timestamp() -> int:
    return timestamp_obj_to_int(__dt.now())
    # return round(__dt.now().timestamp())
