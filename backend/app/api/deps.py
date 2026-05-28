from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.app.database.mongodb import get_db, is_mock_db
from backend.app.utils.security import decode_access_token

# Configure HTTPBearer security scheme
security_scheme = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db = Depends(get_db)
) -> dict:
    """
    Decodes the JWT token from the Authorization header and resolves the current user.
    Supports both BSON ObjectId (for real MongoDB) and string IDs (for local mock database).
    """
    token = credentials.credentials
    user_id = decode_access_token(token)
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Query database
    query = {}
    if is_mock_db:
        query = {"_id": user_id}
    else:
        # Import bson ObjectId dynamically to prevent errors if bson is not fully installed
        try:
            from bson import ObjectId
            query = {"_id": ObjectId(user_id)}
        except Exception:
            query = {"_id": user_id}
            
    user = await db["users"].find_one(query)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found."
        )
        
    # Map MongoDB _id to string for standard API referencing
    user["id"] = str(user["_id"])
    return user
