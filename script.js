// Global variables
let currentTheme = 'dark';
let searchTimeout;
let chatOpen = true;

// Initialize the app
document.addEventListener('DOMContentLoaded', function() {
    initTheme();
    setupEventListeners();
    initChatPanel();
});

// Theme management
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'dark';
    setTheme(savedTheme);
}

function setTheme(theme) {
    currentTheme = theme;
    document.body.className = theme === 'light' ? 'theme-light' : '';
    localStorage.setItem('theme', theme);
    
    // Update theme button icon
    const themeBtn = document.querySelector('.theme-btn i');
    if (themeBtn) {
        themeBtn.className = theme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
    }
}

function toggleTheme() {
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
}

// Event listeners
function setupEventListeners() {
    const locationInput = document.getElementById('locationInput');
    const searchResults = document.getElementById('searchResults');
    
    // Search input with debouncing
    locationInput.addEventListener('input', function() {
        clearTimeout(searchTimeout);
        const query = this.value.trim();
        
        if (query.length < 2) {
            searchResults.style.display = 'none';
            return;
        }
        
        searchTimeout = setTimeout(() => {
            debounceSearch(query);
        }, 200);
    });
    
    // Hide search results when clicking outside
    document.addEventListener('click', function(e) {
        if (!e.target.closest('.search-container')) {
            searchResults.style.display = 'none';
        }
    });
    
    // Enter key to search
    locationInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            handleSearch();
        }
    });
}

// Search functionality
function debounceSearch(query) {
    const searchResults = document.getElementById('searchResults');
    
    // First try backend search
    fetch(`http://localhost:8000/search-location?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(data => {
            if (data && data.name && data.lat && data.lon) {
                // Backend found a single result, display it
                displaySearchResults([data]);
                return;
            }
            // Fallback to direct API for multiple results
            return fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(query)}&count=10&language=en&format=json`);
        })
        .then(response => {
            if (response && response.ok) {
                return response.json();
            }
        })
        .then(data => {
            if (data && data.results) {
                displaySearchResults(data.results);
            }
        })
        .catch(error => {
            console.error('Search error:', error);
            searchResults.style.display = 'none';
        });
}

function displaySearchResults(results) {
    const searchResults = document.getElementById('searchResults');
    searchResults.innerHTML = '';
    
    results.forEach(result => {
        const item = document.createElement('div');
        item.className = 'search-result-item';
        item.innerHTML = `
            <strong>${result.name}</strong><br>
            <small>${result.country || result.admin1 || ''}</small>
        `;
        item.addEventListener('click', () => {
            selectLocation(result);
        });
        searchResults.appendChild(item);
    });
    
    searchResults.style.display = 'block';
}

function selectLocation(location) {
    document.getElementById('locationInput').value = location.name;
    document.getElementById('searchResults').style.display = 'none';
    handleSearch();
}

function handleSearch() {
    const locationInput = document.getElementById('locationInput');
    const query = locationInput.value.trim();
    
    if (!query) {
        showError('Please enter a location');
        return;
    }
    
    // Hide search section and show results
    document.getElementById('searchSection').style.display = 'none';
    document.getElementById('resultsContainer').style.display = 'flex';
    
    // Show reset button
    document.getElementById('resetBtn').style.display = 'flex';
    
    searchLocation(query)
        .then(location => {
            return getWeatherAdvice(location.lat, location.lon, location.name);
        })
        .then(data => {
            updateWeatherDisplay(data);
            updateAdviceDisplay(data);
            showSection('weatherSection');
            showSection('adviceSection');
        })
        .catch(error => {
            console.error('Search error:', error);
            showError(error.message);
            // Show search section again if there's an error
            document.getElementById('searchSection').style.display = 'block';
            document.getElementById('resultsContainer').style.display = 'none';
            // Hide reset button
            document.getElementById('resetBtn').style.display = 'none';
        });
}

function searchLocation(query) {
    return fetch(`http://localhost:8000/search-location?q=${encodeURIComponent(query)}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            // Backend returns a single location object, not an array
            if (data && data.name && data.lat && data.lon) {
                return data;
            }
            throw new Error('No results found');
        });
}

function getWeatherAdvice(lat, lon, name) {
    return fetch(`http://localhost:8000/get-advice?lat=${lat}&lon=${lon}&location_name=${encodeURIComponent(name)}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            return response.json();
        });
}

// Display functions
function updateWeatherDisplay(data) {
    const weatherSection = document.getElementById('weatherSection');
    const locationName = document.getElementById('locationName');
    const locationDetails = document.getElementById('locationDetails');
    const weatherIcon = document.getElementById('weatherIcon');
    const temperature = document.getElementById('temperature');
    const weatherDescription = document.getElementById('weatherDescription');
    const windSpeed = document.getElementById('windSpeed');
    const humidity = document.getElementById('humidity');
    const precipitation = document.getElementById('precipitation');
    
    locationName.textContent = data.location;
    locationDetails.textContent = `${data.weather.weather_description}`;
    
    // Set weather icon based on weather code
    const iconClass = getWeatherIcon(data.weather.weathercode);
    weatherIcon.className = iconClass;
    
    temperature.textContent = `${Math.round(data.weather.temperature)}°C`;
    weatherDescription.textContent = data.weather.weather_description;
    windSpeed.textContent = `${data.weather.windspeed} km/h`;
    humidity.textContent = `${Math.round(data.weather.humidity)}%`;
    precipitation.textContent = `${data.weather.precipitation} mm`;
    
    weatherSection.style.display = 'block';
    weatherSection.style.animation = 'fadeInUp 0.6s ease';
}

function updateAdviceDisplay(data) {
    const adviceSection = document.getElementById('adviceSection');
    const advice = data.advice;
    
    // Update advice content with bullet points
    updateAdviceContent('clothingAdvice', advice.clothing);
    updateAdviceContent('activitiesAdvice', advice.activities);
    updateAdviceContent('plantAdvice', advice.plant_care);
    updateAdviceContent('tipsAdvice', advice.general_tips);
    
    // Generate additional advice
    const healthAdvice = generateHealthAdvice(data.weather);
    const energyAdvice = generateEnergyAdvice(data.weather);
    
    updateAdviceContent('healthAdvice', healthAdvice);
    updateAdviceContent('energyAdvice', energyAdvice);
    
    adviceSection.style.display = 'block';
    
    // Add staggered animation to cards
    const cards = adviceSection.querySelectorAll('.advice-card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.style.animation = 'fadeInUp 0.6s ease';
    });
}

function updateAdviceContent(elementId, content) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    // Convert content to bullet points
    const sentences = content.split('. ').filter(sentence => sentence.trim());
    const bulletPoints = sentences.map(sentence => sentence.trim()).filter(sentence => sentence);
    
    if (bulletPoints.length > 0) {
        element.innerHTML = `<ul>${bulletPoints.map(point => `<li>${point}</li>`).join('')}</ul>`;
    } else {
        element.innerHTML = '<p>No specific advice available for current conditions.</p>';
    }
}

function generateHealthAdvice(weather) {
    const temp = weather.temperature;
    const humidity = weather.humidity;
    
    let advice = [];
    
    if (temp > 30) {
        advice.push('Stay hydrated and avoid prolonged sun exposure');
        advice.push('Consider indoor activities during peak hours');
    } else if (temp < 10) {
        advice.push('Dress warmly and protect against cold');
        advice.push('Monitor for signs of hypothermia');
    }
    
    if (humidity > 80) {
        advice.push('High humidity may affect breathing for some individuals');
        advice.push('Consider air conditioning for comfort');
    }
    
    if (advice.length === 0) {
        advice.push('Weather conditions are favorable for outdoor activities');
        advice.push('Maintain regular hydration and sun protection');
    }
    
    return advice.join('. ') + '.';
}

function generateEnergyAdvice(weather) {
    const temp = weather.temperature;
    const weatherCode = weather.weathercode;
    
    let advice = [];
    
    if (weatherCode >= 1 && weatherCode <= 3) {
        advice.push('Cloudy conditions may affect mood and energy levels');
        advice.push('Consider bright indoor lighting to boost energy');
    } else if (weatherCode >= 95 && weatherCode <= 99) {
        advice.push('Stormy weather may cause anxiety or restlessness');
        advice.push('Practice calming activities indoors');
    } else if (temp > 25) {
        advice.push('Warm weather can boost energy and motivation');
        advice.push('Great time for outdoor activities and exercise');
    } else {
        advice.push('Moderate temperatures support balanced energy levels');
        advice.push('Good conditions for both indoor and outdoor activities');
    }
    
    return advice.join('. ') + '.';
}

function getWeatherIcon(weatherCode) {
    const iconMap = {
        0: 'fas fa-sun',
        1: 'fas fa-cloud-sun',
        2: 'fas fa-cloud',
        3: 'fas fa-cloud',
        45: 'fas fa-smog',
        48: 'fas fa-smog',
        51: 'fas fa-cloud-rain',
        53: 'fas fa-cloud-rain',
        55: 'fas fa-cloud-rain',
        56: 'fas fa-cloud-rain',
        57: 'fas fa-cloud-rain',
        61: 'fas fa-cloud-showers-heavy',
        63: 'fas fa-cloud-showers-heavy',
        65: 'fas fa-cloud-showers-heavy',
        66: 'fas fa-cloud-showers-heavy',
        67: 'fas fa-cloud-showers-heavy',
        71: 'fas fa-snowflake',
        73: 'fas fa-snowflake',
        75: 'fas fa-snowflake',
        77: 'fas fa-snowflake',
        80: 'fas fa-cloud-rain',
        81: 'fas fa-cloud-showers-heavy',
        82: 'fas fa-cloud-showers-heavy',
        85: 'fas fa-snowflake',
        86: 'fas fa-snowflake',
        95: 'fas fa-bolt',
        96: 'fas fa-bolt',
        99: 'fas fa-bolt'
    };
    
    return iconMap[weatherCode] || 'fas fa-cloud';
}

// Utility functions
function showSection(sectionId) {
    document.getElementById(sectionId).style.display = 'block';
}

function hideSection(sectionId) {
    document.getElementById(sectionId).style.display = 'none';
}

function hideAllSections() {
    hideSection('weatherSection');
    hideSection('adviceSection');
    hideSection('errorSection');
}

function showLoading() {
    // You can add a loading spinner here if needed
}

function hideLoading() {
    // Hide loading spinner
}

function showError(message) {
    hideAllSections();
    const errorSection = document.getElementById('errorSection');
    const errorMessage = document.getElementById('errorMessage');
    
    errorMessage.textContent = message;
    errorSection.style.display = 'block';
    errorSection.style.animation = 'fadeInUp 0.6s ease';
}

function retrySearch() {
    // Show search section again
    document.getElementById('searchSection').style.display = 'block';
    document.getElementById('resultsContainer').style.display = 'none';
    
    // Clear the input
    document.getElementById('locationInput').value = '';
    
    // Hide error section
    document.getElementById('errorSection').style.display = 'none';
}

function resetSearch() {
    // Show search section again
    document.getElementById('searchSection').style.display = 'block';
    document.getElementById('resultsContainer').style.display = 'none';
    
    // Clear the input
    document.getElementById('locationInput').value = '';
    
    // Hide reset button
    document.getElementById('resetBtn').style.display = 'none';
    
    // Hide all other sections
    document.getElementById('weatherSection').style.display = 'none';
    document.getElementById('adviceSection').style.display = 'none';
    document.getElementById('errorSection').style.display = 'none';
}

// Chat functionality
function initChatPanel() {
    // Initialize chat panel state
    chatOpen = true;
}

function initChat() {
    // Initialize chat functionality
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }
}

function toggleChat() {
    const chatContent = document.getElementById('chatContent');
    const chatToggle = document.querySelector('.chat-toggle i');
    
    if (chatContent.classList.contains('collapsed')) {
        chatContent.classList.remove('collapsed');
        chatToggle.className = 'fas fa-chevron-up';
    } else {
        chatContent.classList.add('collapsed');
        chatToggle.className = 'fas fa-chevron-down';
    }
}

function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message
    addMessage('user', message);
    input.value = '';
    
    // Send to backend
    fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: message })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        // Handle the ChatResponse structure correctly
        if (data && data.response) {
            addMessage('assistant', data.response);
        } else {
            addMessage('assistant', 'Sorry, I received an unexpected response. Please try again.');
        }
    })
    .catch(error => {
        console.error('Chat error:', error);
        addMessage('assistant', 'Sorry, I encountered an error. Please try again.');
    });
}

function sendSuggestion(suggestion) {
    document.getElementById('chatInput').value = suggestion;
    sendMessage();
}

function addMessage(type, content) {
    const messagesContainer = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = type === 'user' ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = `<p>${content}</p>`;
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    messagesContainer.appendChild(messageDiv);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function handleChatKeyPress(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
} 