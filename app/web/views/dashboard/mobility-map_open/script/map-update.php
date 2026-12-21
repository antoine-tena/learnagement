    window.flyToUniversity = function(uid) {
        const university = universitiesById.get(String(uid));
        if (!university) return;

        const marker = window.MobilityMapState.markerInstances && window.MobilityMapState.markerInstances.get(String(uid));
        if (marker) {
            markers.zoomToShowLayer(marker, () => {
                marker.openPopup();
            });
            document.getElementById('wishesPanel').classList.add('hidden');
        } else {
            // Le marqueur est filtré : on désactive les filtres pour l'afficher
            document.getElementById('semestreSelect').value = 'Tous';
            document.getElementById('filiereSelect').value = 'Toutes';
            const range = document.getElementById('noteMinRange');
            range.value = 20;
            document.getElementById('noteMinValue').innerText = 20;
            updateMap();
            
            // On retente la navigation et l'ouverture lorsque la carte est à jour
            setTimeout(() => {
                window.flyToUniversity(uid);
            }, 100);
        }
    };

    function updateMap() {
        markers.clearLayers();
        window.MobilityMapState.markerInstances = new Map();
        
        // Si l'étudiant a une affectation, on ne montre que cette université
        if (assignment) {
            const u = universitiesById.get(String(assignment.id_partner_university));
            if (u) {
                const marker = L.marker([u.latitude, u.longitude]).bindPopup(popupText(u));
                marker.on('popupopen', () => void window.hydratePopupContent(u));
                window.MobilityMapState.markerInstances.set(String(u.id_partner_university), marker);
                markers.addLayer(marker);
            }
            map.addLayer(markers);
            return;
        }
        
        const selectedSemestre = document.getElementById('semestreSelect').value;
        const selectedFiliere = document.getElementById('filiereSelect').value;
        const selectedNote = parseFloat(document.getElementById('noteMinRange').value);

        const filtered = universities.filter(u => {
            // Affiche univ si note_min <= selectedNote
            const uNote = u.note_min === null ? 0 : parseFloat(u.note_min);
            if (uNote > selectedNote) return false;

            // Filtre le semestre
            if (selectedSemestre === "S8") {
                //return u.annee === 4;
                return u.S8_total_places > 0
            } else if (selectedSemestre === "S9") {
                //return u.annee === 5;
                return u.S9_total_places > 0
            } else {
                return true;
            }
        });

        filtered.forEach(university => {
            const marker = L.marker([university.latitude, university.longitude])
                .bindPopup(popupText(university));

            marker.on('popupopen', () => {
                void window.hydratePopupContent(university);
            });

            window.MobilityMapState.markerInstances.set(String(university.id_partner_university), marker);
            markers.addLayer(marker);
        });
        map.addLayer(markers);
    }

