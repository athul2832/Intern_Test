import pytest
from app import app, db
from flask_jwt_extended import create_access_token
import json

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['JWT_SECRET_KEY'] = 'test_secret'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()

def test_signup(client):
    # Test successful signup
    response = client.post('/api/auth/signup', 
                          data=json.dumps({
                              'email': 'test@example.com',
                              'password': 'password123',
                              'fullName': 'Test User'
                          }),
                          content_type='application/json')
    
    assert response.status_code == 201
    data = json.loads(response.get_data(as_text=True))
    assert 'token' in data
    assert data['user']['email'] == 'test@example.com'
    assert data['user']['fullName'] == 'Test User'
    assert data['user']['role'] == 'user'

def test_signup_duplicate_email(client):
    # First signup
    client.post('/api/auth/signup', 
               data=json.dumps({
                   'email': 'test@example.com',
                   'password': 'password123',
                   'fullName': 'Test User'
               }),
               content_type='application/json')
    
    # Second signup with same email
    response = client.post('/api/auth/signup', 
                          data=json.dumps({
                              'email': 'test@example.com',
                              'password': 'password123',
                              'fullName': 'Another User'
                          }),
                          content_type='application/json')
    
    assert response.status_code == 400
    data = json.loads(response.get_data(as_text=True))
    assert data['message'] == 'User already exists'

def test_login_success(client):
    # Create user first
    client.post('/api/auth/signup', 
               data=json.dumps({
                   'email': 'test@example.com',
                   'password': 'password123',
                   'fullName': 'Test User'
               }),
               content_type='application/json')
    
    # Login with correct credentials
    response = client.post('/api/auth/login',
                          data=json.dumps({
                              'email': 'test@example.com',
                              'password': 'password123'
                          }),
                          content_type='application/json')
    
    assert response.status_code == 200
    data = json.loads(response.get_data(as_text=True))
    assert 'token' in data
    assert data['user']['email'] == 'test@example.com'

def test_login_invalid_credentials(client):
    # Login with incorrect credentials
    response = client.post('/api/auth/login',
                          data=json.dumps({
                              'email': 'nonexistent@example.com',
                              'password': 'wrongpassword'
                          }),
                          content_type='application/json')
    
    assert response.status_code == 400
    data = json.loads(response.get_data(as_text=True))
    assert data['message'] == 'Invalid credentials'

def test_get_current_user_with_token(client):
    # Create and login user
    signup_response = client.post('/api/auth/signup', 
                                 data=json.dumps({
                                     'email': 'test@example.com',
                                     'password': 'password123',
                                     'fullName': 'Test User'
                                 }),
                                 content_type='application/json')
    
    token = json.loads(signup_response.get_data(as_text=True))['token']
    
    # Get current user with valid token
    response = client.get('/api/auth/me',
                         headers={'Authorization': f'Bearer {token}'})
    
    assert response.status_code == 200
    data = json.loads(response.get_data(as_text=True))
    assert data['email'] == 'test@example.com'

def test_get_current_user_without_token(client):
    # Try to get current user without token
    response = client.get('/api/auth/me')
    
    assert response.status_code == 401

def test_update_user_profile(client):
    # Create and login user
    signup_response = client.post('/api/auth/signup', 
                                 data=json.dumps({
                                     'email': 'test@example.com',
                                     'password': 'password123',
                                     'fullName': 'Test User'
                                 }),
                                 content_type='application/json')
    
    token = json.loads(signup_response.get_data(as_text=True))['token']
    
    # Update profile
    response = client.put('/api/users/profile',
                         data=json.dumps({
                             'fullName': 'Updated Name',
                             'email': 'updated@example.com'
                         }),
                         content_type='application/json',
                         headers={'Authorization': f'Bearer {token}'})
    
    assert response.status_code == 200
    data = json.loads(response.get_data(as_text=True))
    assert data['fullName'] == 'Updated Name'
    assert data['email'] == 'updated@example.com'

def test_change_password(client):
    # Create and login user
    signup_response = client.post('/api/auth/signup', 
                                 data=json.dumps({
                                     'email': 'test@example.com',
                                     'password': 'password123',
                                     'fullName': 'Test User'
                                 }),
                                 content_type='application/json')
    
    token = json.loads(signup_response.get_data(as_text=True))['token']
    
    # Change password
    response = client.put('/api/users/change-password',
                         data=json.dumps({
                             'currentPassword': 'password123',
                             'newPassword': 'newpassword456'
                         }),
                         content_type='application/json',
                         headers={'Authorization': f'Bearer {token}'})
    
    assert response.status_code == 200
    data = json.loads(response.get_data(as_text=True))
    assert data['message'] == 'Password changed successfully'

def test_admin_get_all_users(client):
    # Create admin user
    admin_signup_response = client.post('/api/auth/signup', 
                                      data=json.dumps({
                                          'email': 'admin@example.com',
                                          'password': 'admin123',
                                          'fullName': 'Admin User'
                                      }),
                                      content_type='application/json')
    
    admin_data = json.loads(admin_signup_response.get_data(as_text=True))
    admin_token = admin_data['token']
    
    # Update user role to admin (in a real app, this would be done differently)
    from app import User
    with app.app_context():
        admin_user = User.query.filter_by(email='admin@example.com').first()
        admin_user.role = 'admin'
        db.session.commit()
    
    # Create regular user
    client.post('/api/auth/signup', 
               data=json.dumps({
                   'email': 'regular@example.com',
                   'password': 'password123',
                   'fullName': 'Regular User'
               }),
               content_type='application/json')
    
    # Get all users as admin
    response = client.get('/api/users',
                         headers={'Authorization': f'Bearer {admin_token}'})
    
    assert response.status_code == 200
    data = json.loads(response.get_data(as_text=True))
    assert 'users' in data
    assert len(data['users']) >= 1

def test_activate_deactivate_user(client):
    # Create admin user
    admin_signup_response = client.post('/api/auth/signup', 
                                      data=json.dumps({
                                          'email': 'admin@example.com',
                                          'password': 'admin123',
                                          'fullName': 'Admin User'
                                      }),
                                      content_type='application/json')
    
    admin_data = json.loads(admin_signup_response.get_data(as_text=True))
    admin_token = admin_data['token']
    
    # Update admin user role
    from app import User
    with app.app_context():
        admin_user = User.query.filter_by(email='admin@example.com').first()
        admin_user.role = 'admin'
        db.session.commit()
    
    # Create regular user
    user_signup_response = client.post('/api/auth/signup', 
                                     data=json.dumps({
                                         'email': 'user@example.com',
                                         'password': 'password123',
                                         'fullName': 'Regular User'
                                     }),
                                     content_type='application/json')
    
    user_data = json.loads(user_signup_response.get_data(as_text=True))
    user_id = user_data['user']['id']
    
    # Deactivate user
    deactivate_response = client.put(f'/api/users/{user_id}/deactivate',
                                   headers={'Authorization': f'Bearer {admin_token}'})
    
    assert deactivate_response.status_code == 200
    deactivate_data = json.loads(deactivate_response.get_data(as_text=True))
    assert deactivate_data['status'] == 'inactive'
    
    # Activate user
    activate_response = client.put(f'/api/users/{user_id}/activate',
                                 headers={'Authorization': f'Bearer {admin_token}'})
    
    assert activate_response.status_code == 200
    activate_data = json.loads(activate_response.get_data(as_text=True))
    assert activate_data['status'] == 'active'