from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.database.mongodb import get_db
from backend.app.models.schemas import DiseaseInfoResponse

router = APIRouter(prefix="/diseases", tags=["Disease Database"])

@router.get("", response_model=List[DiseaseInfoResponse])
async def list_diseases(limit: int = 50, db = Depends(get_db)):
    """
    Returns a list of all supported plant disease definitions and treatments.
    """
    cursor = db["disease_info"].find()
    records = await cursor.to_list(length=limit)
    
    results = []
    for doc in records:
        results.append({
            "class_name": doc["class_name"],
            "plant": doc["plant"],
            "disease": doc["disease"],
            "description": doc["description"],
            "symptoms": doc["symptoms"],
            "precautions": doc["precautions"],
            "treatments": doc["treatments"]
        })
    return results

@router.get("/{plant}/{disease}", response_model=DiseaseInfoResponse)
async def get_disease_detail(plant: str, disease: str, db = Depends(get_db)):
    """
    Retrieves full details, symptoms, precautions, and treatments for a specific plant disease.
    """
    # Normalize inputs
    # E.g. plant = Tomato, disease = Tomato Early blight
    query = {
        "plant": {"$regex": f"^{plant}$", "$options": "i"},
        "disease": {"$regex": f"^{disease}$", "$options": "i"}
    }
    
    doc = await db["disease_info"].find_one(query)
    if not doc:
        # Try finding by class name suffix
        # E.g. class_name matches Tomato___Early_blight
        # So we query by regex on class_name
        fallback_query = {
            "class_name": {"$regex": f"^{plant}___{disease.replace(' ', '_')}$", "$options": "i"}
        }
        doc = await db["disease_info"].find_one(fallback_query)
        
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No disease record found for Plant: '{plant}' and Disease: '{disease}'."
        )
        
    return {
        "class_name": doc["class_name"],
        "plant": doc["plant"],
        "disease": doc["disease"],
        "description": doc["description"],
        "symptoms": doc["symptoms"],
        "precautions": doc["precautions"],
        "treatments": doc["treatments"]
    }
