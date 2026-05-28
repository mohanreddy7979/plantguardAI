from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.database.mongodb import get_db
from backend.app.models.schemas import UserSignUp, UserLogin, TokenResponse
from backend.app.utils.security import get_password_hash, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserSignUp, db = Depends(get_db)):
    """
    Registers a new user account, hashes the password, and logs them in by returning a JWT token.
    """
    # Normalize email
    email = user_data.email.lower()
    
    # Check if user already exists
    existing_user = await db["users"].find_one({"email": email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )
    
    # Hash the password
    hashed_password = get_password_hash(user_data.password)
    
    # Insert new user record
    new_user = {
        "username": user_data.username,
        "email": email,
        "password": hashed_password,
        "created_at": datetime.now(timezone.utc)
    }
    
    result = await db["users"].insert_one(new_user)
    user_id = str(result.inserted_id)
    
    # Generate token
    token = create_access_token(subject=user_id)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "username": user_data.username,
            "email": email
        }
    }

@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin, db = Depends(get_db)):
    """
    Authenticates a user and returns a JWT access token if credentials are valid.
    """
    # Normalize email
    email = credentials.email.lower()
    
    # Locate user
    user = await db["users"].find_one({"email": email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )
        
    # Check password
    if not verify_password(credentials.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )
        
    user_id = str(user["_id"])
    token = create_access_token(subject=user_id)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "username": user["username"],
            "email": email
        }
    }
