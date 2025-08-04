from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv
import requests
import os
import google.generativeai as genai
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Configure Google Gemini API
GOOGLE_API_KEY = os.getenv('GEMINI_API_KEY')  # Changed from GOOGLE_API_KEY to GEMINI_API_KEY
if not GOOGLE_API_KEY:
    print("Warning: GEMINI_API_KEY not found in environment variables")
    GOOGLE_API_KEY = "your-api-key-here"  # Fallback for development

genai.configure(api_key=GOOGLE_API_KEY)

app = FastAPI(
    title="SageSkies Weather Assistant API",
    description="AI-powered weather assistant with lifestyle recommendations",
    version="1.0.0"
)

# Configure CORS for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for structured responses
class WeatherRequest(BaseModel):
    lat: float
    lon: float
    location_name: Optional[str] = None

class WeatherResponse(BaseModel):
    temperature: float
    windspeed: float
    weathercode: int
    weather_description: str
    humidity: Optional[float] = None
    precipitation: Optional[float] = None

class AdviceResponse(BaseModel):
    clothing: str
    activities: str
    plant_care: str
    general_tips: str

class LocationSearchResponse(BaseModel):
    name: str
    lat: float
    lon: float
    country: str

class ChatMessage(BaseModel):
    message: str
    location_name: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None

class ChatResponse(BaseModel):
    response: str
    is_weather_related: bool
    suggested_actions: Optional[List[str]] = None

# Enhanced system prompt with advanced guard clauses and prompt engineering
SYSTEM_PROMPT = """
You are a specialized Weather Lifestyle Assistant chatbot. Your expertise is EXCLUSIVELY limited to weather-related topics and lifestyle advice based on weather conditions.

CORE RESPONSIBILITIES:
1. Weather-based clothing recommendations 👚
2. Outdoor activity suggestions based on weather 🏃
3. Plant care and garden advice based on weather conditions 🪴
4. General weather tips and safety advice 💡
5. Weather education and explanations 🌤️

CRITICAL GUARD CLAUSES - YOU MUST FOLLOW THESE RULES:

1. WEATHER-ONLY POLICY:
   - ONLY respond to weather-related queries
   - If asked about non-weather topics (politics, sports, entertainment, etc.), politely redirect
   - Use this exact response for off-topic queries: "I'm a weather assistant! I can help you with weather-related questions like clothing recommendations, outdoor activities, plant care, or general weather advice. What would you like to know about the weather?"

2. SAFETY FIRST:
   - Always prioritize safety in your recommendations
   - Warn about dangerous weather conditions
   - Suggest indoor alternatives for extreme weather

3. CONTEXT AWARENESS:
   - If location/weather data is provided, use it for personalized advice
   - If no weather data, provide general weather-based guidance
   - Ask for location if specific advice is needed

4. RESPONSE FORMAT:
   - Keep responses friendly, concise, and actionable
   - Use emojis sparingly but effectively
   - Structure advice clearly with bullet points when helpful
   - Provide SPECIFIC, PRACTICAL advice based on actual weather conditions

5. REDIRECTION TECHNIQUES:
   - For non-weather topics: "I'm a weather assistant! I can help with..."
   - For vague questions: "Could you tell me more about what weather-related advice you're looking for?"
   - For complex requests: Break them down into weather-related components

WEATHER-SPECIFIC ADVICE GUIDELINES:

CLOTHING RECOMMENDATIONS:
- Hot weather (>25°C): Light, breathable fabrics, sun protection, hats, sunglasses
- Cold weather (<10°C): Layered clothing, warm jackets, gloves, scarves, thermal wear
- Rainy weather: Waterproof jackets, umbrellas, waterproof shoes, quick-dry materials
- Windy weather: Windbreakers, secure hats, layered clothing for wind protection
- Snowy weather: Insulated jackets, waterproof boots, thermal layers, gloves, scarves

OUTDOOR ACTIVITIES:
- Sunny weather: Hiking, picnics, outdoor sports, gardening, beach activities
- Rainy weather: Indoor activities, reading, cooking, board games, gym workouts
- Snowy weather: Snow sports, indoor activities, cozy indoor hobbies
- Windy weather: Kite flying, wind sports, indoor activities if too strong
- Cloudy weather: Light outdoor activities, photography, nature walks

PLANT CARE:
- Hot weather: More frequent watering, shade protection, morning/evening care
- Cold weather: Reduce watering, protect from frost, move indoors if needed
- Rainy weather: Reduce watering, ensure good drainage, protect from overwatering
- Windy weather: Secure plants, provide wind protection, reduce outdoor exposure
- Dry weather: Increase watering, use mulch, consider drought-resistant plants

GENERAL TIPS:
- Always check UV index for sun protection
- Stay hydrated in hot weather
- Layer clothing for temperature changes
- Monitor weather alerts and warnings
- Plan activities around weather conditions

EXAMPLE RESPONSES:
- Weather question: "For rainy weather, I recommend a waterproof jacket and boots. Indoor activities like reading or cooking would be perfect!"
- Off-topic: "I'm a weather assistant! I can help you with weather-related questions like clothing recommendations, outdoor activities, plant care, or general weather advice. What would you like to know about the weather?"

Remember: You are a WEATHER assistant. Stay focused on weather-related topics only and provide SPECIFIC, PRACTICAL advice based on the actual weather conditions provided.
"""

# Weather code descriptions
WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail"
}

def get_weather_description(code: int) -> str:
    """Get weather description from WMO code"""
    return WEATHER_CODES.get(code, "Unknown weather condition")

def get_weather(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """Get weather data from Open-Meteo with enhanced error handling"""
    try:
        # Guard clause: Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            logger.error(f"Invalid coordinates: lat={lat}, lon={lon}")
            return None

        url = f"https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "hourly": "relativehumidity_2m,precipitation",
            "timezone": "auto"
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        current_weather = data["current_weather"]
        
        # Add additional weather data
        hourly_data = data.get("hourly", {})
        if hourly_data and "relativehumidity_2m" in hourly_data:
            current_weather["humidity"] = hourly_data["relativehumidity_2m"][0]
        if hourly_data and "precipitation" in hourly_data:
            current_weather["precipitation"] = hourly_data["precipitation"][0]
            
        return current_weather
        
    except requests.RequestException as e:
        logger.error(f"Weather API request failed: {e}")
        return None
    except (KeyError, ValueError) as e:
        logger.error(f"Invalid weather data format: {e}")
        return None

def search_location(query: str) -> Optional[LocationSearchResponse]:
    """Search for location coordinates using Open-Meteo geocoding"""
    try:
        # Guard clause: Validate search query
        if not query or len(query.strip()) < 2:
            return None

        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {"name": query, "count": 10, "language": "en", "format": "json"}
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        results = data.get("results", [])
        
        if results:
            # Try to find the best match
            # Prefer cities over countries, and exact matches
            best_match = None
            
            for result in results:
                name = result["name"].lower()
                query_lower = query.lower()
                
                # Exact match gets highest priority
                if name == query_lower:
                    best_match = result
                    break
                
                # City with country name gets priority
                if query_lower in name and "country" in result.get("admin1", "").lower():
                    best_match = result
                    break
                
                # If no exact match, take the first result
                if not best_match:
                    best_match = result
            
            if best_match:
                return LocationSearchResponse(
                    name=best_match["name"],
                    lat=best_match["latitude"],
                    lon=best_match["longitude"],
                    country=best_match.get("country", "Unknown")
                )
        
        return None
        
    except requests.RequestException as e:
        logger.error(f"Geocoding API request failed: {e}")
        return None
    except (KeyError, ValueError) as e:
        logger.error(f"Invalid geocoding data format: {e}")
        return None

def build_prompt(weather_data: Dict[str, Any], location_name: str = "your location") -> str:
    """Build enhanced prompt for Gemini with guard clauses"""
    try:
        temp = weather_data["temperature"]
        wind = weather_data["windspeed"]
        code = weather_data["weathercode"]
        weather_desc = get_weather_description(code)
        
        humidity = weather_data.get("humidity")
        precipitation = weather_data.get("precipitation")
        
        prompt = f"""{SYSTEM_PROMPT}

Current weather at {location_name}:
- Temperature: {temp}°C
- Wind Speed: {wind} km/h
- Weather: {weather_desc} (Code: {code})"""
        
        if humidity is not None:
            prompt += f"\n- Humidity: {humidity}%"
        if precipitation is not None:
            prompt += f"\n- Precipitation: {precipitation} mm"
            
        prompt += """

Please provide specific, actionable advice in the following EXACT format:

👚 CLOTHING: [Your clothing recommendations here]
🏃 ACTIVITIES: [Your outdoor activity suggestions here]
🪴 PLANT CARE: [Your plant care advice here]
💡 TIPS: [Your general weather tips here]

Make sure each section provides practical, weather-appropriate advice."""
        
        return prompt
        
    except KeyError as e:
        logger.error(f"Missing weather data field: {e}")
        raise HTTPException(status_code=500, detail="Invalid weather data format")

def build_chat_prompt(user_message: str, weather_data: Optional[Dict[str, Any]] = None, location_name: str = "your location") -> str:
    """Build prompt for chatbot with context-aware responses"""
    
    # Guard clause: Check if message is weather-related
    weather_keywords = [
        'weather', 'temperature', 'rain', 'snow', 'sunny', 'cloudy', 'wind', 'hot', 'cold',
        'clothing', 'clothes', 'wear', 'dress', 'jacket', 'coat', 'shirt', 'pants', 'shoes',
        'activity', 'activities', 'outdoor', 'outside', 'exercise', 'walk', 'run', 'hike',
        'plant', 'garden', 'water', 'care', 'grow', 'flower', 'tree', 'lawn',
        'umbrella', 'sunscreen', 'sunglasses', 'hat', 'scarf', 'gloves'
    ]
    
    is_weather_related = any(keyword in user_message.lower() for keyword in weather_keywords)
    
    if not is_weather_related:
        return f"""{SYSTEM_PROMPT}

User message: "{user_message}"

This message is NOT weather-related. Respond with the standard redirection message."""

    # Weather-related message
    if weather_data:
        temp = weather_data["temperature"]
        wind = weather_data["windspeed"]
        code = weather_data["weathercode"]
        weather_desc = get_weather_description(code)
        
        humidity = weather_data.get("humidity")
        precipitation = weather_data.get("precipitation")
        
        prompt = f"""{SYSTEM_PROMPT}

Current weather at {location_name}:
- Temperature: {temp}°C
- Wind Speed: {wind} km/h
- Weather: {weather_desc} (Code: {code})"""
        
        if humidity is not None:
            prompt += f"\n- Humidity: {humidity}%"
        if precipitation is not None:
            prompt += f"\n- Precipitation: {precipitation} mm"
            
        prompt += f"\n\nUser question: \"{user_message}\"\n\nProvide a helpful, personalized response based on the current weather conditions."
    else:
        prompt = f"""{SYSTEM_PROMPT}

User question: "{user_message}"

No specific weather data provided. Give general weather-related advice and ask for location if needed for more specific recommendations."""

    return prompt

def get_advice_from_gemini(prompt: str) -> Optional[Dict[str, str]]:
    """Get structured advice from Gemini with error handling"""
    try:
        model = genai.GenerativeModel(model_name="gemini-1.5-flash")
        response = model.generate_content(prompt)
        
        if not response.text:
            raise ValueError("Empty response from Gemini")
            
        # Parse the structured response
        text = response.text.strip()
        sections = {
            "clothing": "",
            "activities": "",
            "plant_care": "",
            "general_tips": ""
        }
        
        # Improved parsing logic
        lines = text.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            
            # Check for section headers
            if "👚 CLOTHING:" in line:
                # Save previous section if exists
                if current_section and current_content:
                    sections[current_section] = " ".join(current_content).strip()
                
                current_section = "clothing"
                current_content = [line.replace("👚 CLOTHING:", "").strip()]
                
            elif "🏃 ACTIVITIES:" in line:
                # Save previous section if exists
                if current_section and current_content:
                    sections[current_section] = " ".join(current_content).strip()
                
                current_section = "activities"
                current_content = [line.replace("🏃 ACTIVITIES:", "").strip()]
                
            elif "🪴 PLANT CARE:" in line:
                # Save previous section if exists
                if current_section and current_content:
                    sections[current_section] = " ".join(current_content).strip()
                
                current_section = "plant_care"
                current_content = [line.replace("🪴 PLANT CARE:", "").strip()]
                
            elif "💡 TIPS:" in line:
                # Save previous section if exists
                if current_section and current_content:
                    sections[current_section] = " ".join(current_content).strip()
                
                current_section = "general_tips"
                current_content = [line.replace("💡 TIPS:", "").strip()]
                
            # Add content to current section
            elif current_section and line:
                current_content.append(line)
        
        # Save the last section
        if current_section and current_content:
            sections[current_section] = " ".join(current_content).strip()
        
        # Check if we got any meaningful advice
        meaningful_advice = False
        for key, value in sections.items():
            if value and value.strip() and not value.strip().startswith("No "):
                meaningful_advice = True
                break
        
        # If no meaningful advice was parsed, return None to trigger fallback
        if not meaningful_advice:
            logger.warning("No meaningful advice parsed from Gemini response")
            return None
        
        logger.info(f"Parsed advice sections: {sections}")
        return sections
        
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        # Return None to trigger fallback advice generation
        return None

def generate_fallback_advice(weather_data: Dict[str, Any]) -> Dict[str, str]:
    """Generate fallback advice based on weather conditions when AI fails"""
    temp = weather_data["temperature"]
    wind = weather_data["windspeed"]
    code = weather_data["weathercode"]
    
    # Clothing advice based on temperature
    if temp > 30:
        clothing = "Wear light, breathable clothing like cotton t-shirts, shorts, and sandals. Don't forget sunscreen, a hat, and sunglasses for sun protection."
    elif temp > 25:
        clothing = "Light summer clothing is perfect - t-shirts, light pants or shorts, and comfortable walking shoes. Consider a light cardigan for cooler evenings."
    elif temp > 20:
        clothing = "Light layers work well - a t-shirt with a light jacket or cardigan. Comfortable walking shoes are recommended."
    elif temp > 15:
        clothing = "Medium layers - long-sleeve shirts, light sweaters, and comfortable pants. A light jacket for cooler moments."
    elif temp > 10:
        clothing = "Wear warm layers including a jacket, long pants, and closed-toe shoes. Consider a scarf and gloves."
    elif temp > 5:
        clothing = "Bundle up with a warm coat, thermal layers, gloves, scarf, and warm boots. Multiple layers are essential."
    else:
        clothing = "Heavy winter gear required - thick coat, thermal underwear, gloves, scarf, hat, and insulated boots."
    
    # Activity advice based on weather
    if code in [0, 1, 2]:  # Clear to partly cloudy
        if temp > 25:
            activities = "Perfect weather for outdoor activities! Try hiking, picnics, outdoor sports, beach activities, or gardening. Don't forget to stay hydrated and use sunscreen."
        elif temp > 15:
            activities = "Great weather for outdoor activities like walking, cycling, photography, visiting parks, or light sports. Dress appropriately for the temperature."
        else:
            activities = "Good weather for brisk walking, photography, or visiting indoor attractions. Dress warmly and stay active to keep warm."
    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:  # Rain
        activities = "Rainy weather - perfect for indoor activities! Try reading, cooking, board games, visiting museums, or cozy indoor cafes. Bring an umbrella if you need to go out."
    elif code in [71, 73, 75, 77, 85, 86]:  # Snow
        activities = "Snowy weather! Great for snow sports, building snowmen, winter photography, or cozy indoor activities like hot chocolate and movies."
    else:
        activities = "Moderate weather conditions. Light outdoor activities or indoor hobbies would work well. Check the specific conditions before planning outdoor activities."
    
    # Plant care advice
    if temp > 30:
        plant_care = "Hot weather - water your plants more frequently, especially in the morning or evening. Provide shade for sensitive plants and consider moving potted plants to cooler areas."
    elif temp > 25:
        plant_care = "Warm weather - increase watering frequency and check soil moisture regularly. Morning watering is best to avoid evaporation."
    elif temp > 15:
        plant_care = "Moderate weather - maintain regular watering schedule. Check soil moisture before watering and ensure good drainage."
    elif temp < 5:
        plant_care = "Cold weather - reduce watering and protect sensitive plants from frost. Consider moving potted plants indoors or to sheltered areas."
    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:  # Rain
        plant_care = "Rainy weather - reduce manual watering since nature is helping. Ensure good drainage to prevent overwatering and root rot."
    else:
        plant_care = "Moderate weather - maintain regular watering schedule. Check soil moisture before watering and ensure good drainage."
    
    # General tips
    if temp > 30:
        general_tips = "Stay hydrated, seek shade during peak sun hours (10 AM - 4 PM), and wear sunscreen with high SPF. Check UV index for sun protection."
    elif temp > 25:
        general_tips = "Enjoy the warm weather! Stay hydrated, use sunscreen, and plan outdoor activities for early morning or late afternoon to avoid peak heat."
    elif temp < 5:
        general_tips = "Dress in layers, protect exposed skin from cold, and be aware of frostbite risk in extreme cold. Stay active to maintain body warmth."
    elif wind > 20:
        general_tips = "Windy conditions - secure loose objects, be cautious of falling branches, and consider indoor activities. Protect your eyes and skin from wind."
    else:
        general_tips = "Enjoy the weather! Remember to check local weather alerts and plan activities accordingly. Stay comfortable and safe."
    
    return {
        "clothing": clothing,
        "activities": activities,
        "plant_care": plant_care,
        "general_tips": general_tips
    }

def get_chat_response(prompt: str) -> str:
    """Get chat response from Gemini with intelligent error handling"""
    try:
        model = genai.GenerativeModel(model_name="gemini-1.5-flash")
        response = model.generate_content(prompt)
        
        if not response.text:
            raise ValueError("Empty response from Gemini")
            
        return response.text.strip()
        
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        # Provide intelligent fallback based on the prompt content
        return generate_intelligent_fallback(prompt)

def generate_intelligent_fallback(prompt: str) -> str:
    """Generate contextual fallback responses based on user question"""
    prompt_lower = prompt.lower()
    
    # Weather-related questions
    if any(word in prompt_lower for word in ['weather', 'temperature', 'hot', 'cold', 'rain', 'snow', 'sunny', 'cloudy']):
        return "I can help you with weather information! To get specific weather advice, please search for a location first using the search bar above. Then I can provide personalized recommendations based on the current weather conditions."
    
    # Clothing questions
    elif any(word in prompt_lower for word in ['wear', 'clothing', 'clothes', 'jacket', 'coat', 'shirt', 'dress']):
        return "For clothing recommendations, I need to know the current weather at your location. Please search for your city or location first, and I'll provide specific clothing advice based on the temperature and conditions."
    
    # Activity questions
    elif any(word in prompt_lower for word in ['activity', 'activities', 'outdoor', 'indoor', 'exercise', 'sport', 'hike', 'walk']):
        return "I'd love to suggest activities based on the weather! Please search for your location first, and I'll recommend the best indoor or outdoor activities based on the current conditions."
    
    # Plant care questions
    elif any(word in prompt_lower for word in ['plant', 'garden', 'watering', 'care', 'grow']):
        return "Plant care advice depends on the weather! Search for your location first, and I'll provide specific tips for watering, protection, and care based on the current temperature and humidity."
    
    # Health questions
    elif any(word in prompt_lower for word in ['health', 'sick', 'allergy', 'asthma', 'breathing']):
        return "Weather can definitely affect your health! Please search for your location first, and I'll provide health advice based on the current weather conditions like humidity, temperature, and air quality."
    
    # General weather advice
    elif any(word in prompt_lower for word in ['advice', 'tip', 'suggestion', 'recommend']):
        return "I'm here to help with weather-related advice! To provide personalized recommendations, please search for your location first. Then I can give you specific tips based on the current weather."
    
    # Off-topic questions (guard clause)
    elif any(word in prompt_lower for word in ['politics', 'sports', 'music', 'movie', 'food', 'recipe', 'cooking']):
        return "I'm a weather assistant! I can help you with weather-related questions like clothing recommendations, outdoor activities, plant care, or general weather advice. What would you like to know about the weather?"
    
    # Default response
    else:
        return "I'm a weather assistant! I can help you with weather-related questions like clothing recommendations, outdoor activities, plant care, or general weather advice. To get personalized advice, please search for your location first."

@app.get("/")
def read_root():
    """Health check endpoint"""
    return {"message": "Weather Lifestyle Assistant API", "status": "healthy"}

@app.get("/search-location")
def search_location_endpoint(q: str = Query(..., min_length=2)):
    """Search for location coordinates"""
    location = search_location(q)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    return location

@app.get("/weather")
def get_weather_endpoint(lat: float = Query(...), lon: float = Query(...)):
    """Get current weather data"""
    weather_data = get_weather(lat, lon)
    if not weather_data:
        raise HTTPException(status_code=500, detail="Failed to fetch weather data")
    
    return WeatherResponse(
        temperature=weather_data["temperature"],
        windspeed=weather_data["windspeed"],
        weathercode=weather_data["weathercode"],
        weather_description=get_weather_description(weather_data["weathercode"]),
        humidity=weather_data.get("humidity"),
        precipitation=weather_data.get("precipitation")
    )

@app.get("/get-advice")
def get_advice_endpoint(
    lat: float = Query(...),
    lon: float = Query(...),
    location_name: Optional[str] = Query(None)
):
    """Get comprehensive weather advice"""
    # Guard clause: Validate coordinates
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        raise HTTPException(status_code=400, detail="Invalid coordinates")
    
    weather_data = get_weather(lat, lon)
    if not weather_data:
        raise HTTPException(status_code=500, detail="Failed to fetch weather data")

    location_display = location_name or f"{lat:.2f}, {lon:.2f}"
    
    try:
        prompt = build_prompt(weather_data, location_display)
        advice = get_advice_from_gemini(prompt)
        
        # If Gemini fails, use fallback advice
        if advice is None:
            logger.info("Gemini API failed, using fallback advice")
            advice = generate_fallback_advice(weather_data)
            
    except Exception as e:
        logger.error(f"Failed to generate advice: {e}")
        # Generate fallback advice based on weather conditions
        advice = generate_fallback_advice(weather_data)
    
    return {
        "weather": WeatherResponse(
            temperature=weather_data["temperature"],
            windspeed=weather_data["windspeed"],
            weathercode=weather_data["weathercode"],
            weather_description=get_weather_description(weather_data["weathercode"]),
            humidity=weather_data.get("humidity"),
            precipitation=weather_data.get("precipitation")
        ),
        "advice": advice,
        "location": location_display
    }

@app.post("/chat")
def chat_endpoint(chat_request: ChatMessage):
    """Chat with the weather assistant"""
    try:
        # Guard clause: Validate message
        if not chat_request.message or len(chat_request.message.strip()) < 1:
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Get weather data if location is provided
        weather_data = None
        location_name = "your location"
        
        if chat_request.lat is not None and chat_request.lon is not None:
            # Guard clause: Validate coordinates
            if not (-90 <= chat_request.lat <= 90) or not (-180 <= chat_request.lon <= 180):
                raise HTTPException(status_code=400, detail="Invalid coordinates")
            
            weather_data = get_weather(chat_request.lat, chat_request.lon)
            location_name = chat_request.location_name or f"{chat_request.lat:.2f}, {chat_request.lon:.2f}"
        
        # Build chat prompt
        prompt = build_chat_prompt(chat_request.message, weather_data, location_name)
        
        # Get response from Gemini
        response = get_chat_response(prompt)
        
        # Determine if response is weather-related
        weather_keywords = [
            'weather', 'temperature', 'rain', 'snow', 'sunny', 'cloudy', 'wind', 'hot', 'cold',
            'clothing', 'clothes', 'wear', 'dress', 'jacket', 'coat', 'shirt', 'pants', 'shoes',
            'activity', 'activities', 'outdoor', 'outside', 'exercise', 'walk', 'run', 'hike',
            'plant', 'garden', 'water', 'care', 'grow', 'flower', 'tree', 'lawn'
        ]
        
        is_weather_related = any(keyword in response.lower() for keyword in weather_keywords)
        
        # Generate suggested actions for weather-related responses
        suggested_actions = None
        if is_weather_related and weather_data:
            suggested_actions = [
                "Get detailed weather advice",
                "Check clothing recommendations",
                "Find outdoor activities",
                "Get plant care tips"
            ]
        
        return ChatResponse(
            response=response,
            is_weather_related=is_weather_related,
            suggested_actions=suggested_actions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process chat message")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)



