import os
import logging
from flask import Flask
from flask_login import LoginManager
from database import init_lmdb

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key_for_development")

# Initialize Login Manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'index'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'

# Initialize LMDB database
init_lmdb()

@login_manager.user_loader
def load_user(user_id):
    from models import get_user_by_id
    return get_user_by_id(user_id)

# Import routes after app initialization
from routes import *

if __name__ == '__main__':
    # Create model directory if it doesn't exist
    os.makedirs('model', exist_ok=True)
    os.makedirs('data', exist_ok=True)
    app.run(host='0.0.0.0', port=5000, debug=True)
