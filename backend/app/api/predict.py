from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, status
from backend.app.api.deps import get_current_user
from backend.app.database.mongodb import get_db, is_mock_db
from backend.app.ml.preprocessor import ImagePreprocessor
from backend.app.ml.model_manager import model_manager
from backend.app.services.cloudinary_service import storage_service
from backend.app.models.schemas import PredictionResponse, PredictionHistoryResponse

router = APIRouter(prefix="/predict", tags=["Predictions"])

@router.post("/image", response_model=PredictionResponse)
async def predict_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Uploads a single plant image, performs blur detection and validation,
    runs CNN ML classification, generates a Grad-CAM heatmap, resolves
    disease warnings/precautions, logs the transaction, and returns details.
    """
    # 1. Read file bytes
    try:
        file_bytes = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not read upload file: {str(e)}"
        )

    # 2. Validate image format & size (Max 5MB)
    is_valid, validation_msg = ImagePreprocessor.validate_image(file_bytes)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=validation_msg
        )

    # 3. Blur Detection
    is_blurry, blur_var = ImagePreprocessor.is_blurry(file_bytes)

    # 4. Upload original image
    image_url = storage_service.upload_image(file_bytes, prefix="original")

    # 5. Run ML Model Prediction & Grad-CAM
    try:
        prediction_result = model_manager.predict(file_bytes)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference engine failure: {str(e)}"
        )

    # 6. Upload Grad-CAM heatmap overlay image
    heatmap_bytes = prediction_result["heatmap_bytes"]
    heatmap_url = storage_service.upload_image(heatmap_bytes, prefix="heatmap")

    # 7. Fetch disease metadata (symptoms, precautions, treatments) from DB
    disease_info = await db["disease_info"].find_one({
        "plant": prediction_result["plant"],
        "disease": prediction_result["disease"]
    })

    if disease_info:
        symptoms = disease_info.get("symptoms", [])
        precautions = disease_info.get("precautions", [])
        treatments = disease_info.get("treatments", [])
    else:
        # Fallback placeholders in case db seeding is missing
        symptoms = ["Spots on leaves", "Discoloration"]
        precautions = ["Keep plant isolated", "Prune affected leaves"]
        treatments = ["Consult local agronomist", "Apply general organic fungicide"]

    # 8. Log prediction to database history
    prediction_record = {
        "user_id": current_user["id"],
        "plant": prediction_result["plant"],
        "disease": prediction_result["disease"],
        "confidence": prediction_result["confidence"],
        "severity": prediction_result["severity"],
        "image_url": image_url,
        "heatmap_url": heatmap_url,
        "is_blurry": is_blurry,
        "blur_variance": round(blur_var, 2),
        "timestamp": datetime.now(timezone.utc)
    }

    await db["predictions"].insert_one(prediction_record)

    # Assemble and return Response matching schema
    return {
        "success": True,
        "plant": prediction_result["plant"],
        "disease": prediction_result["disease"],
        "confidence": prediction_result["confidence"],
        "severity": prediction_result["severity"],
        "symptoms": symptoms,
        "precautions": precautions,
        "treatments": treatments,
        "top_predictions": prediction_result["top_predictions"],
        "image_url": image_url,
        "heatmap_url": heatmap_url,
        "is_blurry": is_blurry,
        "blur_variance": round(blur_var, 2),
        "timestamp": prediction_record["timestamp"]
    }

@router.post("/batch", response_model=List[PredictionResponse])
async def predict_batch(
    files: List[UploadFile] = File(...),
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Processes multiple plant images sequentially, running validation, prediction,
    Grad-CAM rendering, and history logging for each.
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Batch list cannot be empty."
        )

    results = []
    for file in files:
        try:
            # Re-use image prediction flow
            res = await predict_image(file=file, current_user=current_user, db=db)
            results.append(res)
        except HTTPException as e:
            # If one file fails, we append a failure status instead of breaking the batch
            results.append({
                "success": False,
                "plant": "Unknown",
                "disease": f"Error: {e.detail}",
                "confidence": 0.0,
                "severity": "Unknown",
                "symptoms": [],
                "precautions": [],
                "treatments": [],
                "top_predictions": [],
                "image_url": "",
                "heatmap_url": None,
                "is_blurry": False,
                "blur_variance": 0.0,
                "timestamp": datetime.now(timezone.utc)
            })
            
    return results

@router.get("/history", response_model=List[PredictionHistoryResponse])
async def get_history(
    limit: int = 20,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Retrieves the prediction log history for the currently logged in user.
    """
    query = {"user_id": current_user["id"]}
    
    # Sort by timestamp descending
    cursor = db["predictions"].find(query)
    
    # In motor, we call to_list, in MockDatabase we implemented to_list
    records = await cursor.to_list(length=limit)
    # Ensure chronological descending sort
    records.sort(key=lambda x: x.get("timestamp"), reverse=True)
    
    formatted_records = []
    for doc in records:
        # Convert _id to string for serialization matching schema
        doc_id = str(doc["_id"])
        formatted_records.append({
            "_id": doc_id,
            "plant": doc["plant"],
            "disease": doc["disease"],
            "confidence": doc["confidence"],
            "severity": doc["severity"],
            "image_url": doc["image_url"],
            "heatmap_url": doc.get("heatmap_url"),
            "timestamp": doc["timestamp"]
        })
        
    return formatted_records
