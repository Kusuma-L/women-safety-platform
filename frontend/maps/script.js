
// ==========================================
// 1. CONFIGURATION
// ==========================================

// Backend API base URL.
// Update this when the backend provides its API address.
const API_BASE_URL = "http://127.0.0.1:8000";


// ==========================================
// 2. INITIALIZE MAP
// ==========================================

const map = L.map("map").setView([12.9716, 77.5946], 12);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);


// ==========================================
// 3. DEMO INCIDENT DATA
// ==========================================

// Illustrative locations only.
// These are NOT verified real-world incidents.

const incidents = [
    [12.9716, 77.5946],
    [12.9780, 77.6000],
    [12.9650, 77.5800],
    [12.9850, 77.6100]
];

const incidentMarkers = L.layerGroup();

incidents.forEach(location => {
    L.circleMarker(location, {
        radius: 7,
        color: "#b30000",
        fillColor: "#ff3333",
        fillOpacity: 0.8
    })
    .bindPopup("Demo incident marker — not verified real-world data")
    .addTo(incidentMarkers);
});

incidentMarkers.addTo(map);


// ==========================================
// 4. DEMO HEATMAP
// ==========================================

// Illustrative values only, not actual risk scores.

const heatData = [
    [12.9716, 77.5946, 0.8],
    [12.9780, 77.6000, 0.6],
    [12.9650, 77.5800, 0.9],
    [12.9850, 77.6100, 0.5]
];

let heatLayer = null;

if (typeof L.heatLayer === "function") {
    heatLayer = L.heatLayer(heatData, {
        radius: 30,
        blur: 20,
        maxZoom: 17
    }).addTo(map);
} else {
    console.error("Heatmap plugin not loaded.");
}


// ==========================================
// 5. LAYER CONTROLS
// ==========================================

document.getElementById("incidentLayer")
    .addEventListener("change", function () {
        if (this.checked) {
            map.addLayer(incidentMarkers);
        } else {
            map.removeLayer(incidentMarkers);
        }
    });

document.getElementById("heatmapLayer")
    .addEventListener("change", function () {
        if (!heatLayer) return;

        if (this.checked) {
            map.addLayer(heatLayer);
        } else {
            map.removeLayer(heatLayer);
        }
    });


// ==========================================
// 6. SELECTED LOCATION MARKER
// ==========================================

let selectedLocationMarker = null;


// ==========================================
// 7. UI ELEMENTS
// ==========================================

const locationInput = document.getElementById("location");
const timeInput = document.getElementById("time");
const searchButton = document.getElementById("searchBtn");

const message = document.getElementById("message");
const riskStatus = document.getElementById("riskStatus");
const riskExplanation = document.getElementById("riskExplanation");
const routesContainer = document.getElementById("routes");


// ==========================================
// 8. LOCATION SEARCH
// ==========================================

async function findLocation(location) {

    const url =
        `https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=in&q=${encodeURIComponent(location)}`;

    const response = await fetch(url);

    if (!response.ok) {
        throw new Error("Location search service is unavailable.");
    }

    const results = await response.json();

    if (!results.length) {
        throw new Error("Location not found. Try another location.");
    }

    return {
        latitude: Number(results[0].lat),
        longitude: Number(results[0].lon),
        displayName: results[0].display_name
    };
}


// ==========================================
// 9. RISK API INTEGRATION
// ==========================================

// API-ready structure.
// Actual risk prediction requires a working backend endpoint.

async function getRiskAssessment(latitude, longitude, time) {

    const url = `${API_BASE_URL}/risk/predict`;

    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            latitude: latitude,
            longitude: longitude,
            time: time
        })
    });

    if (!response.ok) {
        throw new Error("Risk assessment API is not available.");
    }

    return await response.json();
}


// ==========================================
// 10. ROUTE API INTEGRATION
// ==========================================

// Actual route alternatives require a working backend endpoint.

async function getAlternativeRoutes(latitude, longitude, time) {

    const url = `${API_BASE_URL}/routes/alternatives`;

    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            latitude: latitude,
            longitude: longitude,
            time: time
        })
    });

    if (!response.ok) {
        throw new Error("Route API is not available.");
    }

    return await response.json();
}


// ==========================================
// 11. DISPLAY RISK INFORMATION
// ==========================================

function displayRisk(data) {

    const level = data.risk_level || data.risk || "Not specified";

    riskStatus.textContent = `Risk Level: ${level}`;

    riskExplanation.textContent =
        data.explanation ||
        data.message ||
        "Risk assessment received. Check the backend explanation for details.";
}


// ==========================================
// 12. DISPLAY ALTERNATIVE ROUTES
// ==========================================

function displayRoutes(data) {

    routesContainer.innerHTML = "";

    const routes = Array.isArray(data)
        ? data
        : (data.routes || []);

    if (routes.length === 0) {
        routesContainer.textContent = "No alternative routes are available.";
        return;
    }

    routes.forEach((route, index) => {

        const card = document.createElement("div");
        card.className = "route-card";

        const heading = document.createElement("h3");
        heading.textContent = route.name || `Route ${index + 1}`;

        const details = document.createElement("p");
        details.textContent =
            `Distance: ${route.distance ?? "Not available"} | ` +
            `Risk: ${route.risk_level ?? route.risk ?? "Not available"}`;

        const explanation = document.createElement("p");
        explanation.textContent =
            route.explanation || route.description ||
            "Route details provided by the backend.";

        const caveat = document.createElement("p");
        caveat.textContent =
            "Safety estimates are not guarantees. Follow local safety guidance.";

        card.append(heading, details, explanation, caveat);
        routesContainer.appendChild(card);
    });
}


// ==========================================
// 13. CHECK SAFETY BUTTON
// ==========================================

searchButton.addEventListener("click", async function () {

    const location = locationInput.value.trim();
    const time = timeInput.value;

    if (!location) {
        message.textContent = "Please enter a location.";
        return;
    }

    searchButton.disabled = true;
    message.textContent = "Searching for location...";
    riskStatus.textContent = "Loading risk information...";
    riskExplanation.textContent = "";
    routesContainer.textContent = "Loading alternative routes...";

    try {

        // Find the selected location.

        const selected = await findLocation(location);

        const latitude = selected.latitude;
        const longitude = selected.longitude;

        // Move map to selected location.

        map.setView([latitude, longitude], 14);

        if (selectedLocationMarker) {
            map.removeLayer(selectedLocationMarker);
        }

        selectedLocationMarker = L.marker([latitude, longitude])
            .addTo(map)
            .bindPopup(`<b>Selected Location</b><br>${selected.displayName}`)
            .openPopup();

        message.textContent =
            `Location found. Selected time: ${time}.`;

        // Request risk and route data from backend.

        const [riskResult, routeResult] = await Promise.allSettled([
            getRiskAssessment(latitude, longitude, time),
            getAlternativeRoutes(latitude, longitude, time)
        ]);

        if (riskResult.status === "fulfilled") {
            displayRisk(riskResult.value);
        } else {
            riskStatus.textContent = "Risk prediction unavailable.";
            riskExplanation.textContent =
                "The backend risk API is not connected or returned an error.";
        }

        if (routeResult.status === "fulfilled") {
            displayRoutes(routeResult.value);
        } else {
            routesContainer.textContent =
                "Alternative routes are unavailable because the route API is not connected.";
        }

    } catch (error) {

        console.error("Safety search error:", error);

        message.textContent = error.message;
        riskStatus.textContent = "Assessment not completed.";
        riskExplanation.textContent = "";
        routesContainer.textContent = "Route information is unavailable.";

    } finally {

        searchButton.disabled = false;

    }
});


// ==========================================
// 14. INITIAL STATUS
// ==========================================

console.log("Member 1 Safety Map loaded successfully.");
