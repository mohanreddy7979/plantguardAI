import asyncio
from typing import Dict, List, Any, Optional
import motor.motor_asyncio
from pymongo.errors import ConnectionFailure
from backend.app.config import settings

# Global DB clients
client = None
db = None
is_mock_db = False

# Fallback In-Memory Storage for local development (if Mongo is not connected)
class MockCollection:
    def __init__(self, name: str):
        self.name = name
        self.data: Dict[str, Dict[str, Any]] = {}

    async def insert_one(self, document: Dict[str, Any]) -> Any:
        # Generate simple ID if missing
        doc_id = document.get("_id") or str(len(self.data) + 1)
        document["_id"] = doc_id
        self.data[doc_id] = document
        
        class InsertResult:
            inserted_id = doc_id
        return InsertResult()

    async def find_one(self, filter_query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for doc in self.data.values():
            match = True
            for k, v in filter_query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                return doc
        return None

    def find(self, filter_query: Dict[str, Any] = None) -> Any:
        filter_query = filter_query or {}
        results = []
        for doc in self.data.values():
            match = True
            for k, v in filter_query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                results.append(doc)
        
        class FindResult:
            def __init__(self, docs):
                self.docs = docs
            async def to_list(self, length: int) -> List[Dict[str, Any]]:
                return self.docs[:length]
        return FindResult(results)

    async def update_one(self, filter_query: Dict[str, Any], update_query: Dict[str, Any], upsert: bool = False) -> Any:
        doc = await self.find_one(filter_query)
        if not doc:
            if upsert:
                # Perform upsert
                new_doc = {**filter_query}
                if "$set" in update_query:
                    new_doc.update(update_query["$set"])
                await self.insert_one(new_doc)
            return None
        
        if "$set" in update_query:
            doc.update(update_query["$set"])
            self.data[doc["_id"]] = doc
            
        class UpdateResult:
            modified_count = 1
        return UpdateResult()

    async def delete_one(self, filter_query: Dict[str, Any]) -> Any:
        doc = await self.find_one(filter_query)
        if doc:
            del self.data[doc["_id"]]
            
        class DeleteResult:
            deleted_count = 1 if doc else 0
        return DeleteResult()

    async def create_index(self, keys: Any, unique: bool = False) -> str:
        return "mock_index"

class MockDatabase:
    def __init__(self):
        self.collections: Dict[str, MockCollection] = {}

    def __getitem__(self, name: str) -> MockCollection:
        if name not in self.collections:
            self.collections[name] = MockCollection(name)
        return self.collections[name]

# Disease Information Seeding Dictionary
DISEASE_METADATA = {
    "Apple___Apple_scab": {
        "description": "Apple scab is a serious disease of apple trees caused by the fungus Venturia inaequalis. It affects leaves, buds, and fruit, causing significant quality loss.",
        "symptoms": ["Olive-green or brown velvety spots on leaves", "Deformed, cracked, or spotted apples", "Premature leaf drop in summer"],
        "precautions": ["Plant scab-resistant apple cultivars", "Rake and destroy fallen leaves in autumn to prevent overwintering", "Ensure proper tree pruning for sunlight and air flow"],
        "treatments": ["Apply copper-based fungicides in early spring at green tip stage", "Apply sulfur spray during rainy periods", "Use systemic fungicides if infection is severe"]
    },
    "Apple___Black_rot": {
        "description": "Black rot is caused by the fungus Botryosphaeria obtusa. It attacks fruit, leaves, and bark, producing frog-eye leaf spots and rotting apples.",
        "symptoms": ["Frog-eye spots (small brown circles with dark borders) on leaves", "Rotting fruit starting from a brown spot with concentric rings", "Sunken cankers on branches and limbs"],
        "precautions": ["Prune out and burn dead wood and cankers during winter", "Remove all mummified apples from trees and the ground", "Control insects that cause skin punctures on fruits"],
        "treatments": ["Apply protective fungicides like Captan or Mancozeb from bud break to harvest", "Spray copper during dormant periods"]
    },
    "Apple___Cedar_apple_rust": {
        "description": "Cedar-apple rust is a fungal disease caused by Gymnosporangium juniperi-virginianae. It requires both apple trees and Eastern Red Cedar trees to complete its life cycle.",
        "symptoms": ["Bright orange-yellow spots on the upper leaf surface", "Tiny tube-like projections (spore cups) on leaf undersides", "Deformed fruit with orange lesions"],
        "precautions": ["Avoid planting apple trees near Eastern Red Cedar trees (keep 1-2 miles apart if possible)", "Remove cedar galls in late winter", "Plant rust-resistant apple varieties"],
        "treatments": ["Apply preventative fungicides (myclobutanil or propiconazole) starting at blossom time"]
    },
    "Apple___healthy": {
        "description": "The apple tree is healthy, displaying vibrant green leaves and clean fruit surfaces without symptoms of fungal or bacterial infection.",
        "symptoms": ["No symptoms detected", "Uniform leaf color", "Clean branches"],
        "precautions": ["Maintain regular watering and fertilization schedules", "Monitor regularly for pests", "Prune annually during dormancy"],
        "treatments": ["No treatment required"]
    },
    "Blueberry___healthy": {
        "description": "The blueberry plant is healthy, showing bright green foliage, strong shoots, and healthy fruit clustering.",
        "symptoms": ["No symptoms detected", "Vigorous green leaves", "Healthy berries"],
        "precautions": ["Prune during winter to maintain canopy light", "Keep soil acidic (pH 4.5-5.5)", "Apply pine needle mulch"],
        "treatments": ["No treatment required"]
    },
    "Cherry_(including_sour)___Powdery_mildew": {
        "description": "Powdery mildew on cherries is caused by Podosphaera clandestina, creating white powdery coatings on leaves and stems.",
        "symptoms": ["White, powdery fungal patches on leaves", "Leaf curling and distortion", "Stunted shoot growth"],
        "precautions": ["Prune trees to improve air flow and light penetration", "Avoid excessive nitrogen fertilizers"],
        "treatments": ["Apply sulfur or horticultural oil sprays", "Apply potassium bicarbonate fungicides"]
    },
    "Cherry_(including_sour)___healthy": {
        "description": "The cherry tree is healthy, displaying shiny green leaves and healthy fruit production.",
        "symptoms": ["No symptoms detected", "Healthy green foliage"],
        "precautions": ["Prune annually in late winter", "Keep soil well-drained"],
        "treatments": ["No treatment required"]
    },
    "Corn___Cercospora_leaf_spot Gray_leaf_spot": {
        "description": "Also known as Gray Leaf Spot, this fungal disease is caused by Cercospora zeae-maydis. It is one of the most yield-limiting diseases of corn in warm, humid regions.",
        "symptoms": ["Tan to gray rectangular leaf lesions bounded by leaf veins", "Blighting of entire leaves under high humidity", "Stalk breakage and lodging"],
        "precautions": ["Rotate crops to non-host plants (like soybeans) for 1-2 years", "Practice conventional tillage to bury crop residues", "Select high-yielding, disease-resistant hybrids"],
        "treatments": ["Apply foliar fungicides (strobilurins or triazoles) before silking if disease pressure is high"]
    },
    "Corn___Common_rust": {
        "description": "Common rust is caused by the fungus Puccinia sorghi. It is prevalent in cool, moist environments and spreads rapidly via wind-borne spores.",
        "symptoms": ["Golden-brown to reddish-orange powdery pustules on both upper and lower leaf surfaces", "Pustules turning dark black as the plant matures", "Leaf chlorosis and premature drying"],
        "precautions": ["Plant resistant corn hybrids", "Plant early to avoid peak spore loads in mid-summer", "Manage weeds that can host the fungus"],
        "treatments": ["Fungicides are rarely economical for field corn but can be applied to sweet corn or seed production fields using triazole mixtures"]
    },
    "Corn___Northern_Leaf_Blight": {
        "description": "Northern corn leaf blight is a fungal disease caused by Exserohilum turcicum. It thrives in wet, cool environments and causes extensive leaf tissue loss.",
        "symptoms": ["Long, cigar-shaped grayish-green lesions on leaves", "Lesions turning dirty-tan as they dry out", "Widespread leaf blighting starting from lower leaves"],
        "precautions": ["Grow resistant hybrids containing Ht genes", "Utilize crop rotation to degrade corn residue", "Implement conservation tillage practices"],
        "treatments": ["Use fungicides if lesions appear prior to silking on susceptible hybrids"]
    },
    "Corn___healthy": {
        "description": "The corn plant is healthy, showing upright dark green leaves, a strong stalk, and healthy ear development.",
        "symptoms": ["No symptoms detected", "Vigorous growth"],
        "precautions": ["Ensure proper nitrogen fertilization", "Control weeds and pests early", "Maintain balanced irrigation"],
        "treatments": ["No treatment required"]
    },
    "Grape___Black_rot": {
        "description": "Black rot is a highly destructive fungal disease of grapes caused by Guignardia bidwellii. It ruins berries and reduces yields drastically if left unchecked.",
        "symptoms": ["Small, reddish-brown circular spots on leaves", "Berries turning soft, then shriveling into hard, black, wrinkled mummies", "Tiny black pimples (fruiting bodies) on infected areas"],
        "precautions": ["Collect and destroy all grape mummies from vines and ground", "Keep vines pruned and tied to allow light and wind penetration", "Remove wild grapes in the vicinity"],
        "treatments": ["Spray fungicides (Mancozeb, Captan, or Myclobutanil) starting at bud break until 4 weeks post-bloom"]
    },
    "Grape___Esca_Black_Measles": {
        "description": "Esca is a complex wood-rotting disease caused by several fungi. It affects the vine vascular system, leading to leaf striping and fruit spotting.",
        "symptoms": ["'Tiger-stripe' leaf patterns (yellowing/browning between veins with green borders)", "Small round dark spots ('measles') on grape skin", "Wood showing dark lines or spongy white rot inside"],
        "precautions": ["Disinfect pruning tools between vines", "Apply wound sealants to large pruning cuts", "Remove and destroy dead vines"],
        "treatments": ["No effective chemical cure; manage vine vigor and replace infected trunks using water shoots"]
    },
    "Grape___Leaf_blight_Isariopsis_Leaf_Spot": {
        "description": "Grape leaf blight is caused by the fungus Pseudocercospora vitis. It primarily infects older leaves late in the season.",
        "symptoms": ["Dull red or brown spots on leaves", "Leaf yellowing and premature defoliation starting from the bottom of the canopy", "Dark patches on leaf undersides"],
        "precautions": ["Avoid overhead irrigation to keep leaves dry", "Promote air circulation by leaf pulling around fruit zones", "Destroy fallen leaves"],
        "treatments": ["Apply copper fungicides or carbendazim if spots appear during early summer"]
    },
    "Grape___healthy": {
        "description": "The grapevine is healthy, displaying dense green foliage, healthy wood structures, and clean grape clusters.",
        "symptoms": ["No symptoms detected", "Robust vine growth"],
        "precautions": ["Maintain annual pruning during winter dormancy", "Provide trellis support", "Regularly inspect under the canopy"],
        "treatments": ["No treatment required"]
    },
    "Orange___Haunglongbing_(Citrus_greening)": {
        "description": "Citrus greening, also known as Huanglongbing (HLB), is caused by the bacterium Candidatus Liberibacter asiaticus and spread by psyllid insects.",
        "symptoms": ["Mottled, asymmetrical yellowing of leaves", "Small, green, bitter, misshapen fruit", "Dieback of twigs and branches"],
        "precautions": ["Control citrus psyllids using insecticides", "Remove and destroy infected trees immediately", "Use disease-free nursery stock"],
        "treatments": ["No cure exists; focus on nutritional sprays to prolong tree productivity and control vectors"]
    },
    "Peach___Bacterial_spot": {
        "description": "Bacterial spot on peach is caused by Xanthomonas campestris pv. pruni, attacking leaves, fruit, and twigs.",
        "symptoms": ["Shot-hole spots (centers fall out leaving holes) on leaves", "Cracked, dark, sunken spots on peaches", "Defoliation and twig cankers"],
        "precautions": ["Plant resistant peach varieties", "Avoid overhead irrigation"],
        "treatments": ["Apply copper sprays during dormant periods", "Apply oxytetracycline during the growing season"]
    },
    "Peach___healthy": {
        "description": "The peach tree is healthy, with vibrant green leaves and clear, clean fruit surfaces.",
        "symptoms": ["No symptoms detected", "Clean leaves and bark"],
        "precautions": ["Prune annually to open center", "Monitor for pests like peach tree borers"],
        "treatments": ["No treatment required"]
    },
    "Pepper__bell___Bacterial_spot": {
        "description": "Bacterial spot of pepper is caused by Xanthomonas campestris pv. vesicatoria. It is a major threat in warm, wet climates, causing spotting and defoliation.",
        "symptoms": ["Small, water-soaked spots on leaf undersides, turning dark brown with raised margins", "Spots on peppers resembling scab-like warts", "Severe leaf yellowing and dropping"],
        "precautions": ["Use certified pathogen-free seeds", "Rotate pepper crops with non-solanaceous plants for at least 2 years", "Avoid handling wet plants"],
        "treatments": ["Apply copper-based sprays combined with Mancozeb to reduce bacterial populations", "Use biopesticides containing Bacillus subtilis"]
    },
    "Pepper__bell___healthy": {
        "description": "The pepper plant is healthy, showing bright green leaves, firm stems, and glossy fruit growth.",
        "symptoms": ["No symptoms detected", "Lush canopy", "Glossy pepper skin"],
        "precautions": ["Ensure proper spacing to prevent humidity build-up", "Provide consistent drip irrigation", "Apply organic mulch"],
        "treatments": ["No treatment required"]
    },
    "Potato___Early_blight": {
        "description": "Early blight is caused by the fungus Alternaria solani. It target older leaves first, reducing potato tuber size and quality.",
        "symptoms": ["Dark brown spots with concentric 'target-board' rings on leaves", "Leaf yellowing around spots followed by leaf death", "Leathery, sunken brown spots on tubers"],
        "precautions": ["Plant certified disease-free seed tubers", "Use a 3-year crop rotation (avoid tomatoes or eggplants)", "Avoid overhead watering; irrigate early in the day"],
        "treatments": ["Apply protective fungicides (Chlorothalonil, Mancozeb) when potatoes reach 6 inches tall or when first spots appear"]
    },
    "Potato___Late_blight": {
        "description": "Late blight, caused by the oomycete Phytophthora infestans, is a catastrophic plant disease (infamous for the Irish Potato Famine). It spreads rapidly in cool, wet weather.",
        "symptoms": ["Large, water-soaked dark green/black lesions on leaves", "White fuzzy mold on leaf undersides in high humidity", "Tubers showing copper-brown dry rot inside"],
        "precautions": ["Destroy all cull piles (dumped waste potatoes)", "Plant resistant varieties", "Harvest only when vines have been dead for 2 weeks"],
        "treatments": ["Apply systemic fungicides (metalaxyl or cymoxanil) immediately upon weather alert or first symptom detection"]
    },
    "Potato___healthy": {
        "description": "The potato plant is healthy, showing lush green leafy mounds, white/pink flowers, and no signs of foliar lesions.",
        "symptoms": ["No symptoms detected", "Lush green stems"],
        "precautions": ["Hill potato plants regularly to protect tubers", "Provide balanced slow-release fertilizer", "Inspect lower canopy weekly"],
        "treatments": ["No treatment required"]
    },
    "Raspberry___healthy": {
        "description": "The raspberry plant is healthy, with clean leaves, strong canes, and clean berry growth.",
        "symptoms": ["No symptoms detected", "Deep green foliage"],
        "precautions": ["Prune out old fruiting canes annually", "Trellis canes to improve sunlight penetration"],
        "treatments": ["No treatment required"]
    },
    "Rice___Brown_Spot": {
        "description": "Brown spot is a fungal disease caused by Bipolaris oryzae. It is often linked to nutrient-deficient or poor soil conditions, reducing grain quality.",
        "symptoms": ["Oval, dark brown lesions with yellow halos on leaves, resembling sesame seeds", "Grains covered in dark brown spots or turning black", "Reduced grain weight and milling quality"],
        "precautions": ["Improve soil fertility by applying balanced N-P-K and silicon fertilizers", "Use clean, certified seeds", "Manage water levels properly"],
        "treatments": ["Treat seeds with fungicides like thiram or carbendazim", "Apply foliar fungicides (tricyclazole or propiconazole) at tillering and booting stages"]
    },
    "Rice___Leaf_Blast": {
        "description": "Rice blast, caused by Magnaporthe oryzae, is one of the most devastating diseases of rice. It can infect all above-ground parts of the plant.",
        "symptoms": ["Spindle-shaped or diamond-shaped lesions with gray centers and reddish-brown borders on leaves", "Lesions enlarging and coalescing, causing leaves to dry and die"],
        "precautions": ["Avoid excess nitrogen fertilizer which increases susceptibility", "Maintain a continuous water depth in fields", "Plant blast-resistant rice cultivars"],
        "treatments": ["Apply systemic fungicides (Tricyclazole, Isoprothiolane, or Azoxystrobin) immediately when lesions appear"]
    },
    "Rice___Neck_Blast": {
        "description": "Neck blast is the most destructive phase of rice blast disease. It occurs when the fungus attacks the neck node at the base of the panicle.",
        "symptoms": ["Neck node turning grayish-brown and rotting", "Panicle breaking or falling over", "Grains remaining empty or poorly filled (chalky)"],
        "precautions": ["Plant resistant varieties", "Time planting to avoid flowering during highly humid, rainy seasons", "Ensure proper soil potassium levels"],
        "treatments": ["Apply protective fungicides (Tricyclazole) at late booting and 50% heading stages to protect the panicle neck"]
    },
    "Rice___healthy": {
        "description": "The rice plant is healthy, presenting clean green leaves and upright, golden, filled panicles.",
        "symptoms": ["No symptoms detected", "Uniform field appearance"],
        "precautions": ["Maintain proper flood irrigation depth", "Apply fertilizer based on leaf color charts", "Remove weed hosts"],
        "treatments": ["No treatment required"]
    },
    "Soybean___healthy": {
        "description": "The soybean plant is healthy, showing bright green trifoliate leaves and healthy pod clusters.",
        "symptoms": ["No symptoms detected", "Clean foliage and pods"],
        "precautions": ["Rotate crop with corn or small grains", "Use certified disease-free seeds"],
        "treatments": ["No treatment required"]
    },
    "Squash___Powdery_mildew": {
        "description": "Powdery mildew on squash is caused by Podosphaera xanthii, covering leaves and vines in powdery white fungal growth.",
        "symptoms": ["White, talcum-like powder on leaf surfaces", "Leaves turning yellow and dying", "Sunburned fruit due to loss of leaf cover"],
        "precautions": ["Plant squash in full sun", "Space plants to promote dry leaves", "Select resistant varieties"],
        "treatments": ["Apply sulfur-based or copper fungicides at first sign", "Apply horticultural oils or potassium bicarbonate"]
    },
    "Strawberry___Leaf_scorch": {
        "description": "Leaf scorch on strawberry is caused by the fungus Diplocarpon earlianum, resulting in purplish spots and leaf drying.",
        "symptoms": ["Numerous small purplish spots on upper leaf surface", "Spots enlarging and joining to form large dark brown patches", "Leaves curling up and drying at margins"],
        "precautions": ["Remove old leaves after harvest", "Avoid overhead irrigation", "Plant resistant cultivars"],
        "treatments": ["Apply protective copper fungicides or captan before bloom and post-harvest"]
    },
    "Strawberry___healthy": {
        "description": "The strawberry plant is healthy, with vibrant dark green leaves, bright white flowers, and glossy red berries.",
        "symptoms": ["No symptoms detected", "Clean, green leaves"],
        "precautions": ["Mulch with clean straw to prevent soil contact", "Keep bed weed-free"],
        "treatments": ["No treatment required"]
    },
    "Tomato___Bacterial_spot": {
        "description": "Tomato bacterial spot is caused by Xanthomonas species. It is a severe disease causing lesions on leaves, stems, and fruit in warm, rainy weather.",
        "symptoms": ["Small, greasy, dark brown/black circular spots on leaves", "Yellowing and defoliation of leaves starting from the bottom", "Scabby, raised black spots on fruit"],
        "precautions": ["Grow certified disease-free seeds and transplants", "Avoid overhead irrigation and working in wet fields", "Rotate crops out of tomatoes/peppers for 2 years"],
        "treatments": ["Spray copper fungicides mixed with Mancozeb weekly", "Apply agricultural streptomycin early in the season (where approved)"]
    },
    "Tomato___Early_blight": {
        "description": "Early blight is caused by Alternaria solani. It targets older tomato foliage, forming target-like rings and leading to leaf drop.",
        "symptoms": ["Concentric dark brown rings (target spots) on older leaves", "Stem lesions near the soil line", "Sunken, leathery black spots on the fruit stem-end"],
        "precautions": ["Space plants to promote drying", "Mulch around the base of the plant to prevent soil splash", "Prune lower leaves that touch the ground"],
        "treatments": ["Use protective copper fungicides or chlorothalonil immediately after transplanting and repeat every 7-10 days"]
    },
    "Tomato___Late_blight": {
        "description": "Late blight is a fast-moving, highly destructive disease caused by Phytophthora infestans. It can kill tomato plants in days under cool, wet conditions.",
        "symptoms": ["Large, dark, water-soaked lesions on leaves and stems", "White velvety growth on leaf undersides in wet weather", "Large, firm, greasy brown blotches on tomato fruit"],
        "precautions": ["Plant late blight-resistant tomato varieties", "Monitor weather warnings for high humidity", "Promptly destroy infected plants to prevent airborne spore spread"],
        "treatments": ["Apply preventative fungicides (Mancozeb, Chlorothalonil) before disease strikes", "Use curatives like metalaxyl upon first observation"]
    },
    "Tomato___Leaf_Mold": {
        "description": "Tomato leaf mold is caused by Passalora fulva, developing under high humidity and poor air circulation.",
        "symptoms": ["Pale green or yellow spots on upper leaf surfaces", "Olive-green, velvety mold growth on leaf undersides", "Leaves curling and dropping prematurely"],
        "precautions": ["Grow resistant cultivars", "Prune lower leaves to improve ventilation", "Keep relative humidity below 85%"],
        "treatments": ["Apply preventative fungicides (chlorothalonil or copper) when conditions favor humidity"]
    },
    "Tomato___Septoria_leaf_spot": {
        "description": "Septoria leaf spot is caused by Septoria lycopersici. It affects leaves, causing spots with dark borders and grey centers.",
        "symptoms": ["Numerous small circular spots with dark brown margins and grey centers", "Tiny black pycnidia (pimples) visible inside spots", "Leaves yellowing and falling off"],
        "precautions": ["Eliminate solanaceous weeds near the plot", "Rotate crops", "Avoid overhead watering"],
        "treatments": ["Apply chlorothalonil or copper fungicides at first sign and repeat every 7-10 days"]
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "description": "Two-spotted spider mites (Tetranychus urticae) pierce plant cells to feed, causing mottling and webbing under warm, dry conditions.",
        "symptoms": ["Fine yellow speckling or stippling on leaves", "Silken webbing on leaf undersides and stems", "Leaves bronzing and drying out"],
        "precautions": ["Maintain adequate watering (mites favor drought-stressed plants)", "Introduce predatory mites"],
        "treatments": ["Apply insecticidal soap or neem oil", "Use miticides like abamectin for severe infestations"]
    },
    "Tomato___Target_Spot": {
        "description": "Target spot is caused by the fungus Corynespora cassiicola, creating spots with concentric rings similar to early blight.",
        "symptoms": ["Small, brown circular spots that expand with concentric rings", "Lesions with yellow halos", "Pits or sunken spots on tomato fruit"],
        "precautions": ["Improve plant spacing", "Do not plant new fields near old diseased fields"],
        "treatments": ["Apply fungicides (azoxystrobin or chlorothalonil) before disease becomes severe"]
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "description": "Tomato Yellow Leaf Curl Virus (TYLCV) is a destructive geminivirus transmitted by silverleaf whiteflies.",
        "symptoms": ["Severe stunting of the plant", "Leaves curling upwards and turning yellow, especially at margins", "Flowers dropping off, leading to zero fruit production"],
        "precautions": ["Control whiteflies using reflective mulches", "Grow resistant tomato varieties", "Install insect-proof nets in nurseries"],
        "treatments": ["No chemical treatment for viruses; apply systemic insecticides to control the whitefly vector"]
    },
    "Tomato___Tomato_mosaic_virus": {
        "description": "Tomato Mosaic Virus (ToMV) is a highly stable virus easily transmitted by physical contact and tools.",
        "symptoms": ["Mottled light and dark green patterns (mosaic) on leaves", "Leaf distortion ('shoestringing')", "Internal browning of fruit walls"],
        "precautions": ["Wash hands with soap and water after handling plants", "Sanitize pruning tools in 10% bleach solution", "Remove infected plants immediately"],
        "treatments": ["No chemical cure exists; plant certified virus-free seed and resistant cultivars"]
    },
    "Tomato___healthy": {
        "description": "The tomato plant is healthy, with deep green leaves, robust yellow flowers, and clean green/red tomatoes.",
        "symptoms": ["No symptoms detected", "Vibrant leaf color", "Clean fruit skin"],
        "precautions": ["Prune suckers regularly to improve air flow", "Support plants with stakes or cages", "Drip irrigate at the roots"],
        "treatments": ["No treatment required"]
    }
}

async def init_db():
    """
    Initializes the database client. Connects to MongoDB Atlas or local DB.
    Falls back to a MockDatabase if connection fails or no URI is provided.
    """
    global client, db, is_mock_db
    
    mongo_url = settings.MONGODB_URL
    if not mongo_url:
        print("MongoDB URL is empty. Initializing in-memory MockDatabase...")
        db = MockDatabase()
        is_mock_db = True
        await seed_disease_info()
        return db

    try:
        # 2-second timeout to avoid blocking startup
        client = motor.motor_asyncio.AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=2000)
        # Verify connection
        await client.admin.command('ping')
        db = client.get_default_database()
        is_mock_db = False
        print(f"Connected successfully to MongoDB at: {mongo_url.split('@')[-1] if '@' in mongo_url else mongo_url}")
        
        # Configure Indexes
        await db["users"].create_index("email", unique=True)
        await db["disease_info"].create_index("class_name", unique=True)
        await db["predictions"].create_index("user_id")
        
        # Seed disease metadata
        await seed_disease_info()
        
    except (ConnectionFailure, Exception) as e:
        print(f"Failed to connect to MongoDB ({str(e)}). Falling back to MockDatabase...")
        db = MockDatabase()
        is_mock_db = True
        await seed_disease_info()
        
    return db

async def get_db():
    """
    Dependency helper to retrieve the active database client.
    """
    global db
    if db is None:
        await init_db()
    return db

async def seed_disease_info():
    """
    Seeds the database with detailed symptoms, precautions, and treatments 
    for all 42 classes if they are not already seeded.
    """
    global db
    print("Seeding disease information collection...")
    
    count = 0
    for class_name, info in DISEASE_METADATA.items():
        plant, disease_raw = class_name.split("___")
        disease_clean = disease_raw.replace("_", " ")
        
        document = {
            "class_name": class_name,
            "plant": plant,
            "disease": "Healthy" if disease_clean.lower() == "healthy" else f"{plant} {disease_clean}",
            "description": info["description"],
            "symptoms": info["symptoms"],
            "precautions": info["precautions"],
            "treatments": info["treatments"]
        }
        
        if is_mock_db:
            await db["disease_info"].update_one(
                {"class_name": class_name},
                {"$set": document},
                upsert=True
            )
            count += 1
        else:
            # Check if exists to avoid redundant writes
            existing = await db["disease_info"].find_one({"class_name": class_name})
            if not existing:
                await db["disease_info"].insert_one(document)
                count += 1
            else:
                # Update to ensure latest data is loaded
                await db["disease_info"].update_one({"class_name": class_name}, {"$set": document})
                count += 1
                
    print(f"Disease seeding complete. Seeded/Updated {count} records.")
