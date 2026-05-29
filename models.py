from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from database import store_data, get_data, list_keys
import uuid
from typing import Optional

class User(UserMixin):
    def __init__(self, id, username, email, password_hash, user_type):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.user_type = user_type  # 'admin' or 'user'

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def save(self):
        """Save user to LMDB"""
        user_data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'password_hash': self.password_hash,
            'user_type': self.user_type
        }
        return store_data(f"user:{self.id}", user_data)

    @staticmethod
    def create_user(username, email, password, user_type):
        """Create a new user"""
        # Check if username or email already exists
        if get_user_by_username(username) or get_user_by_email(email):
            return None
        
        user_id = str(uuid.uuid4())
        password_hash = generate_password_hash(password)
        
        user = User(user_id, username, email, password_hash, user_type)
        if user.save():
            return user
        return None

    @staticmethod
    def authenticate(username, password):
        """Authenticate user"""
        user = get_user_by_username(username)
        if user and user.check_password(password):
            return user
        return None

def get_user_by_id(user_id) -> Optional[User]:
    """Get user by ID"""
    user_data = get_data(f"user:{user_id}")
    if user_data:
        return User(
            user_data['id'],
            user_data['username'],
            user_data['email'],
            user_data['password_hash'],
            user_data['user_type']
        )
    return None

def get_user_by_username(username) -> Optional[User]:
    """Get user by username"""
    user_keys = list_keys("user:")
    for key in user_keys:
        user_data = get_data(key)
        if user_data and user_data['username'] == username:
            return User(
                user_data['id'],
                user_data['username'],
                user_data['email'],
                user_data['password_hash'],
                user_data['user_type']
            )
    return None

def get_user_by_email(email) -> Optional[User]:
    """Get user by email"""
    user_keys = list_keys("user:")
    for key in user_keys:
        user_data = get_data(key)
        if user_data and user_data['email'] == email:
            return User(
                user_data['id'],
                user_data['username'],
                user_data['email'],
                user_data['password_hash'],
                user_data['user_type']
            )
    return None
