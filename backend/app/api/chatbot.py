from fastapi import APIRouter
from backend.app.models.schemas import ChatbotRequest, ChatbotResponse

router = APIRouter(prefix="/chatbot", tags=["Plant Care Chatbot"])

# Rule-based response mapping for student demo
KNOWLEDGE_BASE = [
    {
        "keywords": ["blight", "early blight", "late blight"],
        "answer": (
            "Blight refers to rapid browning and death of plant tissues. Fungal blights thrive in warm, "
            "humid conditions. Make sure to remove infected leaves, improve soil drainage, avoid overhead "
            "sprinklers, and apply organic copper-based fungicides weekly. Crop rotation is highly recommended."
        ),
        "suggested_diseases": ["Tomato Early blight", "Tomato Late blight", "Potato Early blight", "Potato Late blight"]
    },
    {
        "keywords": ["rust", "common rust"],
        "answer": (
            "Rust is a fungal disease producing yellow, orange, or reddish-brown powdery spores on leaves "
            "(prevalent in corn, cereals, and trees). Ensure crop rotation, remove wild weed hosts, and "
            "apply fungicides like triazole or myclobutanil early in the season if symptoms develop."
        ),
        "suggested_diseases": ["Corn Common rust"]
    },
    {
        "keywords": ["spot", "bacterial spot", "leaf spot"],
        "answer": (
            "Leaf spots are caused by bacterial or fungal infections. Bacterial spots (common in tomatoes and peppers) "
            "exhibit small greasy lesions. Use copper-based bactericides combined with Mancozeb. Always work in fields "
            "only when foliage is dry to prevent spreading the pathogen."
        ),
        "suggested_diseases": ["Tomato Bacterial spot", "Pepper Bacterial spot", "Corn Cercospora leaf spot", "Rice Brown Spot"]
    },
    {
        "keywords": ["scab", "apple scab"],
        "answer": (
            "Apple scab creates dark, velvety spots on leaves and corky cracks on fruits. Rake and destroy fallen "
            "leaves in autumn, prune the canopy for air flow, and apply sulfur or copper sprays during green tip stage."
        ),
        "suggested_diseases": ["Apple Apple scab"]
    },
    {
        "keywords": ["blast", "leaf blast", "neck blast"],
        "answer": (
            "Rice blast is a highly destructive fungal disease producing diamond-shaped leaf lesions and rotting nodes. "
            "Avoid over-fertilizing with nitrogen, maintain constant flood levels, and apply systemic fungicides like "
            "Tricyclazole during late booting."
        ),
        "suggested_diseases": ["Rice Leaf Blast", "Rice Neck Blast"]
    },
    {
        "keywords": ["water", "watering", "irrigation", "overwater"],
        "answer": (
            "Proper watering is vital for disease prevention. Overwatering causes root rot and raises humidity, "
            "spurring fungal growth. Use drip irrigation to direct water to the roots, and water early in the morning "
            "so leaves dry off quickly under sunlight."
        ),
        "suggested_diseases": []
    },
    {
        "keywords": ["fertilizer", "nitrogen", "soil", "potassium"],
        "answer": (
            "Balanced soil nutrients protect plants. High nitrogen encourages soft green leaf tissue, which is highly "
            "vulnerable to blast and mildew. Ensure adequate potassium and silicon to build strong plant cell walls "
            "capable of resisting fungal penetration."
        ),
        "suggested_diseases": ["Rice Brown Spot"]
    }
]

@router.post("/ask", response_model=ChatbotResponse)
async def ask_chatbot(request: ChatbotRequest):
    """
    Answers user plant care and diagnostic questions.
    Uses a robust local rules engine for immediate college demonstration,
    extensible to cloud LLM APIs (Gemini/OpenAI).
    """
    query = request.question.lower().strip()
    
    # 1. Look for keyword matches in local knowledge base
    for item in KNOWLEDGE_BASE:
        for kw in item["keywords"]:
            if kw in query:
                return {
                    "answer": item["answer"],
                    "suggested_diseases": item["suggested_diseases"]
                }
                
    # 2. General fallback helpful response
    fallback_answer = (
        "Hello! I am your AI Plant Care Assistant. I can help you with crop advice and diagnostics. "
        "I noticed your question matches general agricultural queries. For a precise diagnosis, "
        "please upload a photo of the affected plant leaf to our '/api/v1/predict/image' endpoint. "
        "This will generate a Grad-CAM neural network heatmap highlighting potential issues. "
        "For general guidelines, ask me about 'watering', 'blight', 'rust', or 'spots'."
    )
    
    return {
        "answer": fallback_answer,
        "suggested_diseases": []
    }
