
// ==========================================
// WOMEN SAFETY ZONE - MEMBER 1 FRONTEND
// Standalone demonstration - no backend API
// ==========================================

// 1. INITIALIZE MAP
const map = L.map("map").setView([12.9716, 77.5946], 12);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);

// 2. DEMO INCIDENT LOCATIONS
// These are illustrative markers, NOT actual incidents.
const incidents = [
    [12.9716, 77.5946],
    [12.9780, 77.6000],
    [12.9650, 77.5800],
    [12.9850, 77.6100],
    [12.9600, 77.5900]
];

const incidentMarkers = L.layerGroup();

incidents.forEach(location => {
    L.circleMarker(location, {
        radius: 7,
        color: "#b30000",
        fillColor: "#ff3333",
        fillOpacity: 0.8
    })
    .bindPopup("Illustrative incident marker — not verified real-world data")
    .addTo(incidentMarkers);
});

incidentMarkers.addTo(map);

// 3. DEMO HEATMAP
const heatData = [
    [12.9716, 77.5946, 0.8],
    [12.9780, 77.6000, 0.6],
    [12.9650, 77.5800, 0.9],
    [12.9850, 77.6100, 0.5],
    [12.9600, 77.5900, 0.7]
];

let heatLayer = null;

if (typeof L.heatLayer === "function") {
    heatLayer = L.heatLayer(heatData, {
        radius: 30,
        blur: 20,
        maxZoom: 17
    }).addTo(map);
}

// 4. MAP LAYER CONTROLS
document.getElementById("incidentLayer").addEventListener("change", function () {
    if (this.checked) {
        map.addLayer(incidentMarkers);
    } else {
        map.removeLayer(incidentMarkers);
    }
});

document.getElementById("heatmapLayer").addEventListener("change", function () {
    if (!heatLayer) return;

    if (this.checked) {
        map.addLayer(heatLayer);
    } else {
        map.removeLayer(heatLayer);
    }
});

// 5. UI ELEMENTS
const locationInput = document.getElementById("location");
const timeInput = document.getElementById("time");
const searchButton = document.getElementById("searchBtn");
const message = document.getElementById("message");
const riskStatus = document.getElementById("riskStatus");
const riskExplanation = document.getElementById("riskExplanation");
const routesContainer = document.getElementById("routes");

let selectedMarker = null;

// 6. LOCATION SEARCH
async function findLocation(location) {
    const url =
        `https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=in&q=${encodeURIComponent(location)}`;

    const response = await fetch(url);

    if (!response.ok) {
        throw new Error("Location search is temporarily unavailable. Please try again.");
    }

    const results = await response.json();

    if (!results.length) {
        throw new Error("Location not found. Please enter another Indian location.");
    }

    return {
        latitude: Number(results[0].lat),
        longitude: Number(results[0].lon),
        displayName: results[0].display_name
    };
}

// 7. DEMO RISK ASSESSMENT
function displayDemoRisk(time) {
    const riskLevels = {
        morning: {
            level: "Low",
            explanation: "Morning is shown as a lower-risk period in this illustrative demonstration."
        },
        afternoon: {
            level: "Moderate",
            explanation: "Afternoon is shown with a moderate demo risk level."
        },
        evening: {
            level: "Moderate",
            explanation: "Evening is shown with a moderate demo risk level. Consider lighting and activity in the area."
        },
        night: {
            level: "High",
            explanation: "Night is shown with a higher demo risk level. Consider travelling with trusted support and checking local conditions."
        }
    };

    const result = riskLevels[time];

    riskStatus.textContent = `Demo Risk Level: ${result.level}`;
    riskExplanation.textContent =
        result.explanation +
        " This is simulated information, not a real prediction based on verified incident data.";
}

// 8. DEMO ALTERNATIVE ROUTES
function displayDemoRoutes(time) {
    routesContainer.innerHTML = "";

    const routes = [
        {
            name: "Route Option 1",
            distance: "2.5 km (sample)",
            description: "Illustrative main-road option with nearby public activity."
        },
        {
            name: "Route Option 2",
            distance: "3.1 km (sample)",
            description: "Illustrative alternative through a different set of roads."
        },
        {
            name: "Route Option 3",
            distance: "2.8 km (sample)",
            description: "Illustrative option for comparing distance and travel conditions."
        }
    ];

    routes.forEach(route => {
        const card = document.createElement("div");
        card.className = "route-card";

        const heading = document.createElement("h3");
        heading.textContent = route.name;

        const distance = document.createElement("p");
        distance.textContent = `Distance: ${route.distance}`;

        const description = document.createElement("p");
        description.textContent = route.description;

        const caveat = document.createElement("p");
        caveat.textContent =
            "Illustrative route only. This is not an actual calculated or verified safe route.";

        card.append(heading, distance, description, caveat);
        routesContainer.appendChild(card);
    });
}

// 9. CHECK SAFETY BUTTON
searchButton.addEventListener("click", async function () {
    const location = locationInput.value.trim();
    const time = timeInput.value;

    if (!location) {
        message.textContent = "Please enter a location.";
        return;
    }

    searchButton.disabled = true;
    message.textContent = "Searching for location...";
    riskStatus.textContent = "Loading demo assessment...";
    riskExplanation.textContent = "";
    routesContainer.textContent = "Loading route examples...";

    try {
        const selected = await findLocation(location);

        map.setView([selected.latitude, selected.longitude], 14);

        if (selectedMarker) {
            map.removeLayer(selectedMarker);
        }

        selectedMarker = L.marker([
            selected.latitude,
            selected.longitude
        ]).addTo(map);

        selectedMarker.bindPopup("Selected location").openPopup();

        displayDemoRisk(time);
        displayDemoRoutes(time);

        message.textContent =
            `Location found. Selected time: ${time}. Demo information displayed.`;

    } catch (error) {
        message.textContent = error.message;
        riskStatus.textContent = "Assessment could not be displayed.";
        riskExplanation.textContent = "Please check the location and try again.";
        routesContainer.textContent = "Route examples are unavailable for this search.";
    } finally {
        searchButton.disabled = false;
    }
});

console.log("Member 1 standalone safety map loaded.");
