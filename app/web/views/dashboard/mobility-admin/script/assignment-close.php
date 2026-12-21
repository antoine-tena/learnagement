    window.saveQuotas = async function() {
        // Implementation logic for saving quotas
    };

    window.loadQuotas = async function() {
        // Implementation logic for loading quotas
    };

    window.closeAssignmentPhase = function () {
        window.requireConfirmation(
            "Cette action va clôturer la phase d'acceptation. TOUTES les affectations actuellement 'en attente' seront définitivement passées à 'refusé'.",
            async function () {
                try {
                    // const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/admin/mobility/assignment/close";
                    // const response = await fetch(url, {
                    //     method: 'POST',
                    //     headers: {
                    //         'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
                    //         'Content-Type': 'application/json'
                    //     }
                    // });
                    // if (!response.ok) throw new Error("Erreur lors de la clôture des affectations");

                    //ToDo Check
                    const response = await fetch("/api.php?path=/university/admin/mobility/assignment/close", {
                        method: 'POST',
                        //body: JSON.stringify(payload)
                    });
                    if (!response.ok) {
                        throw new Error(`Response status: ${response.status}`);
                    }

                    alert("Opération terminée avec succès. Toutes les affectations en attente ont été refusées.");

                    // Recharger les données pour rafraîchir l'interface
                    if (typeof refreshAllData === 'function') {
                        refreshAllData();
                    }

                } catch (error) {
                    console.error(error);
                    alert("Erreur: " + error.message);
                }
            }
        );
    };

