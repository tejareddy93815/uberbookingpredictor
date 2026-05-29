import lmdb
import pickle
import os
from typing import Optional, Dict, Any

# LMDB database path
DB_PATH = 'uber_analytics.lmdb'

def init_lmdb():
    """Initialize LMDB database"""
    if not os.path.exists(DB_PATH):
        env = lmdb.open(DB_PATH, map_size=1024*1024*100)  # 100MB
        env.close()

def get_lmdb_env():
    """Get LMDB environment"""
    return lmdb.open(DB_PATH, map_size=1024*1024*100)

def store_data(key: str, data: Any) -> bool:
    """Store data in LMDB"""
    try:
        env = get_lmdb_env()
        with env.begin(write=True) as txn:
            txn.put(key.encode(), pickle.dumps(data))
        env.close()
        return True
    except Exception as e:
        print(f"Error storing data: {e}")
        return False

def get_data(key: str) -> Optional[Any]:
    """Retrieve data from LMDB"""
    try:
        env = get_lmdb_env()
        with env.begin() as txn:
            data = txn.get(key.encode())
        env.close()
        if data:
            return pickle.loads(data)
        return None
    except Exception as e:
        print(f"Error retrieving data: {e}")
        return None

def delete_data(key: str) -> bool:
    """Delete data from LMDB"""
    try:
        env = get_lmdb_env()
        with env.begin(write=True) as txn:
            success = txn.delete(key.encode())
        env.close()
        return success
    except Exception as e:
        print(f"Error deleting data: {e}")
        return False

def list_keys(prefix: str = '') -> list:
    """List all keys with optional prefix"""
    try:
        env = get_lmdb_env()
        keys = []
        with env.begin() as txn:
            cursor = txn.cursor()
            for key, _ in cursor:
                key_str = key.decode()
                if key_str.startswith(prefix):
                    keys.append(key_str)
        env.close()
        return keys
    except Exception as e:
        print(f"Error listing keys: {e}")
        return []
