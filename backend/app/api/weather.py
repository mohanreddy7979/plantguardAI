import httpx
from fastapi import APIRouter, Query
from backend.app.config import settings
from backend.app.models.schemas import WeatherAdvisoryResponse

router = APIRouter(prefix="/weather", tags=["Agro Weather Advisory"])

@router.get("/advisory", response_model=WeatherAdvisoryResponse)
async def get_weather_advisory(
    location: str = Query(..., description="City or region name for agricultural weather checks")
):
    """
    Retrieves temperature and humidity conditions for a location and runs an agricultural
    risk engine to warn about atmospheric conditions conducive to specific plant diseases.
    """
    temp_c = 24.5
    humidity = 85
    condition = "Overcast"
    api_source = "Mocked Agro-Weather Engine (API key empty)"
    
    # 1. Fetch live weather if OpenWeather key is configured
    if settings.OPENWEATHER_API_KEY:
        try:
            url = f"https://api.openweathermap.org/data/2.5/weather?q={location}&appid={settings.OPENWEATHER_API_KEY}&units=metric"
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=3.0)
                if response.status_code == 200:
                    data = response.json()
                    temp_c = data["main"]["temp"]
                    humidity = data["main"]["humidity"]
                    condition = data["weather"][0]["main"]
                    api_source = "OpenWeatherMap Live API"
                else:
                    api_source = f"Mocked (Live API returned code {response.status_code})"
        except Exception as e:
            api_source = f"Mocked (Live API call error: {str(e)})"

    # 2. Run Agricultural Rules Engine
    risk_level = "Low"
    disease_warnings = []
    advisory = "Weather conditions are optimal. Keep monitoring crops daily."
    
    if humidity > 80 and temp_c > 20:
        risk_level = "High"
        disease_warnings = ["Late Blight (Phytophthora)", "Early Blight", "Fungal Leaf Spots", "Bacterial Spot"]
        advisory = (
            f"ALERT ({api_source}): High relative humidity ({humidity}%) and warm weather ({temp_c:.1f}°C) "
            "are critical catalysts for fungal spore germination. Avoid overhead irrigation, prune lower leaves "
            "to prevent soil splashing, and consider pre-emptive organic copper sprays."
        )
    elif humidity > 70 and 10 <= temp_c <= 20:
        risk_level = "Medium"
        disease_warnings = ["Rust (Puccinia)", "Downy Mildew", "Powdery Mildew"]
        advisory = (
            f"ADVISORY ({api_source}): Cool, damp conditions ({temp_c:.1f}°C, {humidity}% humidity) "
            "predispose crops (especially corn, grapes, and wheat) to rust and mildew. Check leaf undersides "
            "for white fuzzy growth or orange powder. Keep foliage dry."
        )
    elif temp_c > 32 and humidity < 40:
        risk_level = "Medium"
        disease_warnings = ["Spider Mites", "Leaf Scorching", "Drought Stress"]
        advisory = (
            f"ADVISORY ({api_source}): Hot, dry conditions ({temp_c:.1f}°C, {humidity}% humidity) "
            "trigger rapid reproduction of spider mites and soil moisture depletion. Ensure deep root watering "
            "during early morning hours and apply shading mulch."
        )
    else:
        advisory = (
            f"INFO ({api_source}): Stable weather conditions detected ({temp_c:.1f}°C, {humidity}% humidity). "
            "Fungal risk is low. Maintain regular watering schedules and monitor for biting insects."
        )

    return {
        "location": f"{location} ({api_source})",
        "temp_c": round(temp_c, 1),
        "humidity": humidity,
        "condition": condition,
        "risk_level": risk_level,
        "disease_warnings": disease_warnings,
        "advisory": advisory
    }
