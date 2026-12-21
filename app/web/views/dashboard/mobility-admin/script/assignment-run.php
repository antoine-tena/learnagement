    let assignmentPollInterval = null;

    function startAssignmentPolling() {
        if (assignmentPollInterval) clearInterval(assignmentPollInterval);

        assignmentPollInterval = setInterval(async () => {
            try {
                // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/assignment/status", {
                //     method: 'GET',
                //     headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
                // });

                const response = await fetch("/api.php?path=/university/admin/assignment/status");
                if (!response.ok) {
                    throw new Error(`Response status: ${response.status}`);
                }

                if (response.ok) {
                    const status = await response.json();

                    document.getElementById('assignmentProgressBar').style.width = `${status.progress}%`;
                    document.getElementById('assignmentProgressPercent').innerText = `${status.progress}%`;
                    document.getElementById('assignmentProgressText').innerText = status.step;

                    if (status.error) {
                        clearInterval(assignmentPollInterval);
                        alert("Erreur dans l'algorithme : " + status.error);
                        resetAssignmentUI();
                    } else if (status.progress >= 100 || !status.is_running) {
                        clearInterval(assignmentPollInterval);
                        setTimeout(() => {
                            document.getElementById('procedureModal').classList.add('hidden');
                            alert("Algorithme terminé ! (Affectations enregistrées)");
                            resetAssignmentUI();
                            refreshAllData();
                        }, 500);
                    }
                }
            } catch (e) {
                console.error("Polling error", e);
            }
        }, 500);
    }

    function resetAssignmentUI() {
        document.getElementById('assignmentActions').classList.remove('hidden');
        document.getElementById('assignmentProgressContainer').classList.add('hidden');
        document.getElementById('assignmentProgressBar').style.width = '0%';
        document.getElementById('assignmentProgressPercent').innerText = '0%';
        document.getElementById('assignmentProgressText').innerText = 'Démarrage...';
    }

    window.runAssignmentExec = async function () {
        const payload = {
            annee_eligible: 4, // Procédure exclusive aux 4ème année
            mobility_quotas: window.mobilityQuotas
        };

        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/assignment/run", {
            //     method: 'POST',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     },
            //     body: JSON.stringify(payload)
            // });
            //
            // if (!response.ok) {
            //     const err = await parseApiError(response);
            //     alert("Erreur lors de l'affectation: " + err);
            //     return;
            // }

            //ToDo Check
            const response = await fetch("/api.php?path=/university/admin/assignment/run", {
                method: 'POST',
                body: JSON.stringify(payload)
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            document.getElementById('assignmentActions').classList.add('hidden');
            document.getElementById('assignmentProgressContainer').classList.remove('hidden');

            startAssignmentPolling();
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

