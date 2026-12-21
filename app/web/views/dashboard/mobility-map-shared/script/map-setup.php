    const map = L.map('map').setView([48.85, 2.35], 4);
    const wishedUniversities = new Map();
    const popupState = new Map();
    window.MobilityMapState = {
        popupState,
        wishedUniversities,
    };

    // In a flex layout, Leaflet can initialize before final dimensions are settled.
    requestAnimationFrame(() => map.invalidateSize());

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(map);

    const markers = L.markerClusterGroup();

