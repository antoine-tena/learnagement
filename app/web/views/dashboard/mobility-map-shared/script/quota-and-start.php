    const fetchStudentQuota = async () => {
        //const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/etudiant/" + window.ENV.USER_ID + "/quota?annee_scolaire=2025-2026";
        try {
            //const response = await fetch(url, { headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` } });
            const response = await fetch("/api.php?path=/university/etudiant/" + window.ENV.USER_ID + "/quota?annee_scolaire=2025-2026");
            if (response.ok) {
                const data = await response.json();
                if (data) {
                    const container = document.getElementById('studentQuotaContainer');
                    if (container) container.classList.remove('hidden');
                    
                    const filiereNameEl = document.getElementById('quotaFiliereName');
                    if (filiereNameEl) filiereNameEl.innerText = data.filiere || 'Filière';
                    
                    const s8El = document.getElementById('quotaS8Count');
                    if (s8El) s8El.innerText = data.S8 ?? 0;
                    
                    const s9El = document.getElementById('quotaS9Count');
                    if (s9El) s9El.innerText = data.S9 ?? 0;
                }
            }
        } catch (e) {
            console.error("Erreur quota", e);
        }
    };

    window.updateMap = updateMap; // Pour pouvoir appeler depuis le PHP
    renderWishesList();
    if (campaignOpen && !assignment) {
        fetchStudentQuota();
    }
    updateMap();
    if (assignment) {
        // Cacher les contrôles inutiles si affecté
        const mapControls = document.getElementById('mapControls');
        if(mapControls) mapControls.classList.add('hidden');
        document.getElementById('filterForm').classList.add('hidden');
        document.getElementById('wishesPanel').classList.add('hidden');
        
        // Ouvrir automatiquement la popup de la destination affectée
        setTimeout(() => {
            window.flyToUniversity(assignment.id_partner_university);
        }, 500);
    }
