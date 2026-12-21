    const map = L.map('map').setView([48.85, 2.35], 4);
    const expandedStudentRows = new Set();
    const expandedUniversityRows = new Set();
    const popupState = new Map();
    const wishesCountByUniversityId = new Map();
    const submittedWishesByStudent = new Map();
    const wishesFilieresSet = new Set();
    window.MobilityMapState = {
        popupState,
        submittedWishesByStudent,
        semesters: [],
    };

    // In a flex layout, Leaflet can initialize before final dimensions are settled.
    requestAnimationFrame(() => map.invalidateSize());

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(map);

    const markers = L.markerClusterGroup();

    const fetchUniversityCatalog = async () => {
        //const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/admin/catalog";
        let universities = [];
        try {
            // const response = await fetch(url, {
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     }
            // });
            // if (!response.ok) {
            //     throw new Error(`Response status: ${response.status}`);
            // }

            const response = await fetch("/api.php?path=/university/admin/catalog");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const data = await response.json();
            if (data && data.universities && data.semesters) {
                universities = data.universities;
                window.MobilityMapState.semesters = data.semesters;
            } else {
                universities = Array.isArray(data) ? data : [];
                window.MobilityMapState.semesters = [
                    { id: 4, label: "S8" },
                    { id: 5, label: "S9" }
                ];
            }
        } catch (error) {
            console.error(error.message);
            window.MobilityMapState.semesters = [
                { id: 4, label: "S8" },
                { id: 5, label: "S9" }
            ];
        }

        return universities;
    }

    const fetchWishes = async () => {
        //const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/admin/wishes";
        let wishes = [];
        try {
            // const response = await fetch(url, {
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     }
            // });
            // if (!response.ok) {
            //     throw new Error(`Response status: ${response.status}`);
            // }

            const response = await fetch("/api.php?path=/university/admin/wishes");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            wishes = await response.json();
        } catch (error) {
            console.error(error.message);
        }

        return wishes;
    }

