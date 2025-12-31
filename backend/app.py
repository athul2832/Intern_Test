from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta
from os import environ
import re

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = environ.get('SECRET_KEY', 'fallback_secret_key')
app.config['SQLALCHEMY_DATABASE_URI'] = environ.get('DATABASE_URL', 'sqlite:///usermanagement.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = environ.get('JWT_SECRET_KEY', 'fallback_jwt_secret')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

# Extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)
CORS(app)

# User Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default='user', nullable=False)  # 'user' or 'admin'
    status = db.Column(db.String(20), default='active', nullable=False)  # 'active' or 'inactive'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    def __repr__(self):
        return f'<User {self.email}>'

# Validation functions
def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    # At least 6 characters
    return len(password) >= 6

# Helper function to serialize user object
def serialize_user(user):
    return {
        'id': user.id,
        'email': user.email,
        'fullName': user.full_name,
        'role': user.role,
        'status': user.status,
        'createdAt': user.created_at.isoformat() if user.created_at else None,
        'updatedAt': user.updated_at.isoformat() if user.updated_at else None,
        'lastLogin': user.last_login.isoformat() if user.last_login else None
    }

# Authentication routes
@app.route('/api/auth/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('email') or not data.get('password') or not data.get('fullName'):
            return jsonify({'message': 'Email, password, and full name are required'}), 400
        
        email = data['email'].strip().lower()
        password = data['password']
        full_name = data['fullName'].strip()
        
        # Validate email format
        if not validate_email(email):
            return jsonify({'message': 'Invalid email format'}), 400
        
        # Validate password length
        if not validate_password(password):
            return jsonify({'message': 'Password must be at least 6 characters long'}), 400
        
        # Validate full name length
        if len(full_name) < 2:
            return jsonify({'message': 'Full name must be at least 2 characters long'}), 400
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            return jsonify({'message': 'User already exists'}), 400
        
        # Hash password
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        
        # Create new user
        user = User(
            email=email,
            password=hashed_password,
            full_name=full_name,
            role='user',  # Default role
            status='active'
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Create JWT token
        access_token = create_access_token(identity={'id': user.id, 'role': user.role})
        
        return jsonify({
            'token': access_token,
            'user': serialize_user(user)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'message': 'Email and password are required'}), 400
        
        email = data['email'].strip().lower()
        password = data['password']
        
        # Find user by email
        user = User.query.filter_by(email=email).first()
        
        if not user or not bcrypt.check_password_hash(user.password, password):
            return jsonify({'message': 'Invalid credentials'}), 400
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # Create JWT token
        access_token = create_access_token(identity={'id': user.id, 'role': user.role})
        
        return jsonify({
            'token': access_token,
            'user': serialize_user(user)
        }), 200
        
    except Exception as e:
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    try:
        current_user_id = get_jwt_identity()['id']
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        return jsonify(serialize_user(user)), 200
        
    except Exception as e:
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    # In a real application, you might want to blacklist the token
    # For this implementation, we'll just return a success message
    return jsonify({'message': 'Logged out successfully'}), 200

# User management routes
@app.route('/api/users', methods=['GET'])
@jwt_required()
def get_all_users():
    try:
        current_user = get_jwt_identity()
        
        # Only admin can access all users
        if current_user['role'] != 'admin':
            return jsonify({'message': 'Admin access required'}), 403
        
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        
        # Calculate offset
        offset = (page - 1) * limit
        
        # Get users with pagination
        users = User.query.offset(offset).limit(limit).all()
        total = User.query.count()
        
        users_data = [serialize_user(user) for user in users]
        
        return jsonify({
            'users': users_data,
            'pagination': {
                'currentPage': page,
                'totalPages': (total + limit - 1) // limit,
                'totalUsers': total,
                'hasNext': page < (total + limit - 1) // limit,
                'hasPrev': page > 1
            }
        }), 200
        
    except Exception as e:
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/users/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    try:
        current_user_id = get_jwt_identity()['id']
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        return jsonify(serialize_user(user)), 200
        
    except Exception as e:
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/users/profile', methods=['PUT'])
@jwt_required()
def update_user_profile():
    try:
        current_user_id = get_jwt_identity()['id']
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        data = request.get_json()
        
        if not data:
            return jsonify({'message': 'No data provided'}), 400
        
        full_name = data.get('fullName', user.full_name).strip()
        email = data.get('email', user.email).strip().lower()
        
        # Validate full name
        if len(full_name) < 2:
            return jsonify({'message': 'Full name must be at least 2 characters long'}), 400
        
        # Validate email format
        if not validate_email(email):
            return jsonify({'message': 'Invalid email format'}), 400
        
        # Check if email is already taken by another user
        existing_user = User.query.filter_by(email=email).first()
        if existing_user and existing_user.id != current_user_id:
            return jsonify({'message': 'Email already in use'}), 400
        
        # Update user
        user.full_name = full_name
        user.email = email
        db.session.commit()
        
        return jsonify(serialize_user(user)), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/users/change-password', methods=['PUT'])
@jwt_required()
def change_password():
    try:
        current_user_id = get_jwt_identity()['id']
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        data = request.get_json()
        
        if not data or not data.get('currentPassword') or not data.get('newPassword'):
            return jsonify({'message': 'Current password and new password are required'}), 400
        
        current_password = data['currentPassword']
        new_password = data['newPassword']
        
        # Validate new password
        if not validate_password(new_password):
            return jsonify({'message': 'New password must be at least 6 characters long'}), 400
        
        # Check current password
        if not bcrypt.check_password_hash(user.password, current_password):
            return jsonify({'message': 'Current password is incorrect'}), 400
        
        # Hash new password
        hashed_new_password = bcrypt.generate_password_hash(new_password).decode('utf-8')
        user.password = hashed_new_password
        db.session.commit()
        
        return jsonify({'message': 'Password changed successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/users/<int:user_id>/activate', methods=['PUT'])
@jwt_required()
def activate_user(user_id):
    try:
        current_user = get_jwt_identity()
        
        # Only admin can activate users
        if current_user['role'] != 'admin':
            return jsonify({'message': 'Admin access required'}), 403
        
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        user.status = 'active'
        db.session.commit()
        
        return jsonify(serialize_user(user)), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Server error occurred'}), 500

@app.route('/api/users/<int:user_id>/deactivate', methods=['PUT'])
@jwt_required()
def deactivate_user(user_id):
    try:
        current_user = get_jwt_identity()
        
        # Only admin can deactivate users
        if current_user['role'] != 'admin':
            return jsonify({'message': 'Admin access required'}), 403
        
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        user.status = 'inactive'
        db.session.commit()
        
        return jsonify(serialize_user(user)), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Server error occurred'}), 500

# Create tables
@app.before_first_request
def create_tables():
    db.create_all()
    
    # Create a default admin user if none exists
    if not User.query.filter_by(role='admin').first():
        admin_user = User(
            email='admin@example.com',
            password=bcrypt.generate_password_hash('admin123').decode('utf-8'),
            full_name='Admin User',
            role='admin',
            status='active'
        )
        db.session.add(admin_user)
        db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create a default admin user if none exists
        if not User.query.filter_by(role='admin').first():
            admin_user = User(
                email='admin@example.com',
                password=bcrypt.generate_password_hash('admin123').decode('utf-8'),
                full_name='Admin User',
                role='admin',
                status='active'
            )
            db.session.add(admin_user)
            db.session.commit()
    
    app.run(debug=True, host='0.0.0.0', port=5000)