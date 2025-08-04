from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import requests
import os
import google.generativeai as genai

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI()

# Allow frontend access (for later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# System prompt
SYSTEM_PROMPT = """
You are a microclimate lifestyle assistant. You provide weather-based advice in three categories:
1. What to wear 👚
2. Outdoor activity suggestions 🏃
3. Home & garden care tips 🪴

Be friendly, concise, and context-aware. Do not respond to anything outside these topics.
"""

# Get weather data from Open-Meteo
def get_weather(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
    res = requests.get(url)
    if res.status_code != 200:
        return None
    data = res.json()["current_weather"]
    return data

# Format input to send to Gemini
def build_prompt(weather_data, location_name="your location"):
    temp = weather_data["temperature"]
    wind = weather_data["windspeed"]
    code = weather_data["weathercode"]

    return f"""{SYSTEM_PROMPT}

Current weather at {location_name}:
- Temperature: {temp}°C
- Wind Speed: {wind} km/h
- Weather Code: {code}

Give helpful advice in all three categories.
"""

# Gemini call
def get_advice_from_gemini(prompt):
    model = genai.GenerativeModel(model_name="gemini-1.5-flash")

    response = model.generate_content(prompt)
    return response.text

@app.get("/get-advice")
def get_advice(lat: float = Query(...), lon: float = Query(...)):
    weather_data = get_weather(lat, lon)
    if not weather_data:
        return {"error": "Could not fetch weather"}

    prompt = build_prompt(weather_data)
    advice = get_advice_from_gemini(prompt)
    return {"advice": advice}

from fastapi.staticfiles import StaticFiles

app.mount("/assets", StaticFiles(directory="frontend/assets"), name="assets")
app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")
