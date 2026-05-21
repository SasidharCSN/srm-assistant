from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
import bcrypt
from db import users_collection
import uuid

router = APIRouter(prefix="/auth", tags=["Authentication"])

class SignupRequest(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@router.post("/signup")
def signup_user(request: SignupRequest):
    # Enforce unique emails across the system
    if users_collection.find_one({"email": request.email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash the password directly with modern pure bcrypt
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(request.password.encode('utf-8'), salt).decode('utf-8')
    user_id = str(uuid.uuid4())
    
    user_doc = {
        "user_id": user_id,
        "first_name": request.first_name,
        "last_name": request.last_name,
        "email": request.email,
        "password": hashed_password
    }
    
    users_collection.insert_one(user_doc)
    return {"message": "User created successfully", "user_id": user_id, "name": request.first_name}

@router.post("/login")
def login_user(request: LoginRequest):
    # Lookup the user by email
    user = users_collection.find_one({"email": request.email})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or password")
    
    # Verify the provided password string matches the stored pure bcrypt hash
    if not bcrypt.checkpw(request.password.encode('utf-8'), user["password"].encode('utf-8')):
        raise HTTPException(status_code=400, detail="Invalid email or password")
        
    return {
        "message": "Login successful", 
        "user_id": user["user_id"], 
        "name": user["first_name"]
    }
