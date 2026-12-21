    window.launchCampaignExec = async function () {
        try {
            document.getElementById('campaignLaunchControls').classList.add('hidden');
            const progressContainer = document.getElementById('campaignProgressContainer');
            const progressBar = document.getElementById('campaignProgressBar');
            const progressPercent = document.getElementById('campaignProgressPercent');
            const progressText = document.getElementById('campaignProgressText');
            
            progressContainer.classList.remove('hidden');
            progressBar.style.width = '0%';
            progressPercent.textContent = '0%';
            progressText.textContent = "Nettoyage et initialisation...";
            
            // Simuler l'avancement pendant le fetch (qui est synchrone et peut prendre quelques secondes)
            let currentProgress = 0;
            const simulateProgress = setInterval(() => {
                if (currentProgress < 90) {
                    currentProgress += Math.random() * 15;
                    if (currentProgress > 90) currentProgress = 90;
                    progressBar.style.width = currentProgress + '%';
                    progressPercent.textContent = Math.floor(currentProgress) + '%';
                    
                    if (currentProgress > 30 && currentProgress < 60) {
                        progressText.textContent = "Calcul des Z-scores en cours...";
                    } else if (currentProgress >= 60) {
                        progressText.textContent = "Sauvegarde des données...";
                    }
                }
            }, 500);

            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/campaign/launch", {
            //     method: 'POST',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     },
            //     body: JSON.stringify({ doublants: window.doublantsArray })
            // });

            //ToDo Check
            const response = await fetch("/api.php?path=/university/admin/campaign/launch", {
                method: 'POST',
                body: JSON.stringify({ doublants: window.doublantsArray })
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }
            
            clearInterval(simulateProgress);
            progressBar.style.width = '100%';
            progressPercent.textContent = '100%';
            progressText.textContent = "Campagne lancée avec succès !";

            if (response.ok) {
                setTimeout(() => {
                    alert("Campagne lancée et scores calculés avec succès !");
                    window.doublantsArray = [];
                    window.renderDoublantsList();
                    progressContainer.classList.add('hidden');
                    document.getElementById('campaignLaunchControls').classList.remove('hidden');
                    if (typeof refreshAllData === 'function') {
                        refreshAllData();
                    }
                }, 500);
            } else {
                const err = await response.json();
                alert("Erreur: " + (err.detail || "Impossible de lancer la campagne"));
                progressContainer.classList.add('hidden');
                document.getElementById('campaignLaunchControls').classList.remove('hidden');
            }
        } catch (e) {
            console.error("Erreur lancement campagne", e);
            alert("Erreur lors du lancement de la campagne.");
            document.getElementById('campaignProgressContainer').classList.add('hidden');
            document.getElementById('campaignLaunchControls').classList.remove('hidden');
        }
    };

    window.launchCampaign = function () {
        window.requireConfirmation(
            "Êtes-vous sûr de vouloir lancer la campagne ? Cela calculera les Moyennes Centrées Réduites de tous les étudiants de 4ème/5ème année et écrasera les affectations/vœux des doublants ajoutés.",
            window.launchCampaignExec
        );
    };

    window.resetStudentWishes = async function (idParam) {
        let id = typeof idParam === 'string' || typeof idParam === 'number' ? idParam : null;
        if (!id) return;

        if (!confirm("Êtes-vous sûr de vouloir annuler la soumission de cet étudiant ? Il repassera en statut 'En cours'.")) {
            return;
        }

        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/reset-wishes/" + id, {
            //     method: 'POST',
            //     headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
            // });

            //ToDo Check
            const response = await fetch("/api.php?path=/university/admin/mobility/reset-wishes/" + id, {
                method: 'POST',
                //body: JSON.stringify({ doublants: window.doublantsArray })
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                alert("Soumission annulée avec succès.");
                window.fetchSubmittedStudents();
                if (typeof refreshAllData === 'function') {
                    refreshAllData();
                }
            } else {
                alert("Erreur lors de l'annulation.");
            }
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

