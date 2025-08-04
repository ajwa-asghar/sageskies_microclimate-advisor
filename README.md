# SageSkies - AI-Powered Weather Assistant

A sophisticated weather-based AI assistant that provides personalized lifestyle recommendations including clothing suggestions, outdoor activities, plant care tips, and health advice based on real-time weather data.

## Overview

SageSkies combines advanced weather forecasting with AI-powered insights to deliver contextual lifestyle recommendations. The application features a modern, responsive interface with an intelligent chatbot that specializes in weather-related queries.

## Features

### Core Functionality
- Real-time weather data integration via Open-Meteo API
- AI-powered recommendations using Google Gemini
- Intelligent chatbot with weather-focused guard clauses
- Location search with autocomplete functionality
- Responsive design optimized for desktop and mobile

### Weather Analysis
- Current temperature, wind speed, and humidity
- Weather condition descriptions and codes
- Precipitation probability and UV index data
- Geographic location validation and coordinates

### AI Recommendations
- Clothing suggestions based on temperature and conditions
- Outdoor and indoor activity recommendations
- Plant care advice considering weather factors
- Health and wellness tips
- General weather-related guidance

### User Interface
- Clean, professional dark theme design
- Centered layout with balanced spacing
- Floating AI assistant chat panel
- Responsive grid layout for recommendations
- Smooth animations and hover effects

## Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **Uvicorn**: ASGI server for high performance
- **Google Generative AI**: Advanced language model integration
- **Open-Meteo API**: Free weather data service
- **Pydantic**: Data validation and serialization

### Frontend
- **HTML5**: Semantic markup structure
- **CSS3**: Modern styling with CSS Grid and Flexbox
- **JavaScript**: Interactive functionality and API integration
- **Font Awesome**: Icon library for visual elements

### Development Tools
- **Python 3.12**: Core programming language
- **pip**: Package management
- **dotenv**: Environment variable management

## Project Structure

```
sageskies_microclimate-advisor/
├── backend/
│   ├── main.py                 # FastAPI application
│   └── requirements.txt        # Python dependencies
├── index.html                  # Main frontend page
├── style.css                   # Application styling
├── script.js                   # Frontend functionality
├── Procfile                    # Deployment configuration
├── render.yaml                 # Render deployment config
├── railway.json                # Railway deployment config
├── vercel.json                 # Vercel deployment config
├── fly.toml                    # Fly.io deployment config
└── README.md                   # Project documentation
```

## Installation

### Prerequisites
- Python 3.12 or higher
- pip package manager
- Google Gemini API key

### Local Development Setup

1. Clone the repository:
```bash
git clone https://github.com/ajwa-asghar/sageskies_microclimate-advisor.git
cd sageskies_microclimate-advisor
```

2. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install backend dependencies:
```bash
cd backend
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
# Create .env file in backend directory
echo "GEMINI_API_KEY=your_gemini_api_key_here" > .env
```

5. Start the backend server:
```bash
python main.py
```

6. Serve the frontend (in a new terminal):
```bash
# From project root
python3 -m http.server 3000
```

7. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000

## API Endpoints

### Core Endpoints
- `GET /`: Health check endpoint
- `GET /search-location?q={query}`: Location search with autocomplete
- `GET /get-advice?lat={lat}&lon={lon}&location_name={name}`: Weather advice generation
- `POST /chat`: AI chatbot interaction

### Response Formats
All endpoints return JSON responses with appropriate HTTP status codes and error handling.

## Deployment

### Render (Recommended)
1. Push code to GitHub repository
2. Connect repository to Render dashboard
3. Configure environment variables
4. Deploy using render.yaml configuration

### Alternative Platforms
- **Railway**: Use railway.json configuration
- **Vercel**: Use vercel.json configuration
- **Fly.io**: Use fly.toml configuration

### Environment Variables
- `GEMINI_API_KEY`: Google Gemini API authentication key

## Usage

### Basic Workflow
1. Enter location in search bar
2. Select desired location from autocomplete
3. View weather summary and recommendations
4. Interact with AI assistant for additional queries

### AI Assistant Features
- Weather-related question handling
- Contextual response generation
- Guard clause enforcement for topic relevance
- Fallback responses for API limitations

## Development

### Code Structure
- Modular FastAPI application with clear separation of concerns
- Comprehensive error handling and logging
- Type hints and Pydantic models for data validation
- Responsive frontend with modern CSS practices

### Testing
- Backend health check endpoint for deployment verification
- Frontend functionality testing through browser interface
- API endpoint testing via curl or Postman

### Performance Considerations
- Efficient API rate limiting and caching
- Optimized database queries and response times
- Responsive design for various screen sizes
- Minimal external dependencies

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -m 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For technical support or feature requests, please open an issue in the GitHub repository.

## Acknowledgments

- Open-Meteo for free weather data API
- Google Gemini for AI capabilities
- FastAPI community for framework support
