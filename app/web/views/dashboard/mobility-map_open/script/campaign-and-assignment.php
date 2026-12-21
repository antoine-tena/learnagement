    // Vérifier le statut de la campagne avant tout
    //const campaignStatusUrl = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/etudiant/" + window.ENV.USER_ID + "/campaign-status";
    let campaignOpen = false;
    try {
        /*const statusRes = await fetch(campaignStatusUrl, {
            headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
        });*/

        const statusRes = await fetch("/api.php?path=university/etudiant/" + window.ENV.USER_ID + "/campaign-status/");
        if (statusRes.ok) {
            const statusData = await statusRes.json();
            campaignOpen = statusData.is_open === true;
        }
    } catch (e) {
        console.error("Impossible de récupérer le statut de la campagne", e);
    }
    window.MobilityMapState.campaignOpen = campaignOpen;

    // Afficher la bannière et le message dans le panel vœux si campagne fermée
    if (campaignOpen) {
        const badge = document.getElementById('campaignOpenBadge');
        if (badge) badge.classList.remove('hidden');
    } else {
        const banner = document.getElementById('campaignClosedBanner');
        const notice = document.getElementById('campaignClosedNotice');
        const wishesEmpty = document.getElementById('wishesEmpty');
        const wishesList = document.getElementById('wishesList');
        const wishesCount = document.getElementById('wishesCount');
        const wishesBtn = document.getElementById('wishesBtn');
        const wishesPanel = document.getElementById('wishesPanel');
        
        if (banner) banner.classList.remove('hidden');
        if (notice) notice.classList.remove('hidden');
        if (wishesEmpty) wishesEmpty.classList.add('hidden');
        if (wishesList) wishesList.classList.add('hidden');
        if (wishesCount) wishesCount.classList.add('hidden');
        if (wishesBtn) wishesBtn.classList.add('hidden');
        if (wishesPanel) wishesPanel.classList.add('hidden');
    }

    const universities = await fetchUniversities();
    const universitiesById = new Map(
        universities.map((u) => [String(u.id_partner_university), u])
    );
    window.MobilityMapState.universitiesById = universitiesById;

    const fetchAssignment = async () => {
        //const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/etudiant/" + window.ENV.USER_ID + "/assignment";
        try {
            /*const response = await fetch(url, {
                headers: {
                    "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
                    "Content-Type": "application/json"
                }
            });*/

            const response = await fetch("/api.php?path=/university/etudiant/" + window.ENV.USER_ID + "/assignment/");
            if (response.ok) {
                return await response.json();
            }
        } catch (error) {
            console.error(error.message);
        }
        return null;
    }
    
    let assignment = await fetchAssignment();
    window.MobilityMapState.assignment = assignment;

    async function refreshWishesFromServer() {
        const wishes = await fetchWishes();
        wishedUniversities.clear();
        wishes.forEach((wish) => {
            wishedUniversities.set(`${wish.id_partner_university}-${wish.id_semestre}`, wish);
        });
    }
    await refreshWishesFromServer();

