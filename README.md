# Mini User Management System

## Project Overview & Purpose

This is a full-stack web application that manages user accounts with different roles and permissions. The system supports user authentication, role-based authorization, and basic user lifecycle management. It demonstrates understanding of authentication flows, API security, role-based access control (RBAC), and clean architectural patterns.

## Tech Stack

### Backend
- Python (Flask)
- SQLAlchemy for database operations
- Flask-JWT-Extended for authentication
- Flask-Bcrypt for password hashing
- Flask-CORS for cross-origin resource sharing
- Dotenv for environment variables

### Frontend
- React (with Hooks)
- React Router DOM for routing
- Redux Toolkit for state management
- Material UI (MUI) for UI components
- Axios for API requests

## Setup Instructions

### Backend Setup
1. Navigate to the backend directory: `cd backend`
2. Install dependencies: `pip install -r requirements.txt`
3. Create a `.env` file in the backend directory with the following variables:
   ```
   SECRET_KEY=your_secret_key_here
   JWT_SECRET_KEY=your_jwt_secret_key_here
   DATABASE_URL=sqlite:///usermanagement.db
   ```
4. Start the development server: `python app.py`

### Frontend Setup
1. Navigate to the frontend directory: `cd frontend`
2. Install dependencies: `npm install`
3. Create a `.env` file in the frontend directory with the following variable:
   ```
   REACT_APP_API_URL=http://localhost:5000/api
   ```
4. Start the development server: `npm start`

## Environment Variables

### Backend (.env)
- `SECRET_KEY` - Secret key for Flask app
- `JWT_SECRET_KEY` - Secret key for JWT token generation
- `DATABASE_URL` - Database connection string

### Frontend (.env)
- `REACT_APP_API_URL` - Base URL for the backend API

## Deployment Instructions

### Backend Deployment
The backend can be deployed to platforms like Render, Railway, or Heroku. Make sure to set the environment variables in your deployment platform.

### Frontend Deployment
The frontend can be deployed to platforms like Vercel or Netlify. The build command is `npm run build`.

## API Documentation

### Authentication Endpoints

#### POST /api/auth/signup
- Description: Create a new user account
- Request Body:
  ```json
  {
    "email": "user@example.com",
    "password": "password123",
    "fullName": "John Doe"
  }
  ```
- Response: 
  ```json
  {
    "token": "jwt_token",
    "user": {
      "id": "user_id",
      "email": "user@example.com",
      "fullName": "John Doe",
      "role": "user",
      "status": "active"
    }
  }
  ```

#### POST /api/auth/login
- Description: Authenticate user and return token
- Request Body:
  ```json
  {
    "email": "user@example.com",
    "password": "password123"
  }
  ```
- Response:
  ```json
  {
    "token": "jwt_token",
    "user": {
      "id": "user_id",
      "email": "user@example.com",
      "fullName": "John Doe",
      "role": "user",
      "status": "active"
    }
  }
  ```

#### GET /api/auth/me
- Description: Get current user information
- Headers: Authorization: Bearer {token}
- Response:
  ```json
  {
    "id": "user_id",
    "email": "user@example.com",
    "fullName": "John Doe",
    "role": "user",
    "status": "active",
    "createdAt": "2023-01-01T00:00:00.000Z",
    "updatedAt": "2023-01-01T00:00:00.000Z"
  }
  ```

#### POST /api/auth/logout
- Description: Logout user (client-side token removal)
- Headers: Authorization: Bearer {token}
- Response: `{ "message": "Logged out successfully" }`

### User Management Endpoints

#### GET /api/users
- Description: Get all users (admin only)
- Headers: Authorization: Bearer {token}
- Query Parameters: `page` (default: 1), `limit` (default: 10)
- Response:
  ```json
  {
    "users": [...],
    "pagination": {
      "currentPage": 1,
      "totalPages": 1,
      "totalUsers": 1,
      "hasNext": false,
      "hasPrev": false
    }
  }
  ```

#### GET /api/users/profile
- Description: Get current user profile
- Headers: Authorization: Bearer {token}
- Response: User object

#### PUT /api/users/profile
- Description: Update current user profile
- Headers: Authorization: Bearer {token}
- Request Body:
  ```json
  {
    "fullName": "Updated Name",
    "email": "updated@example.com"
  }
  ```
- Response: Updated user object

#### PUT /api/users/change-password
- Description: Change current user password
- Headers: Authorization: Bearer {token}
- Request Body:
  ```json
  {
    "currentPassword": "current_password",
    "newPassword": "new_password"
  }
  ```
- Response: `{ "message": "Password changed successfully" }`

#### PUT /api/users/:id/activate
- Description: Activate user (admin only)
- Headers: Authorization: Bearer {token}
- Response: Updated user object

#### PUT /api/users/:id/deactivate
- Description: Deactivate user (admin only)
- Headers: Authorization: Bearer {token}
- Response: Updated user object