    window.exportWishes = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/wishes/export", {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) {
            //     alert("Erreur lors de l'exportation des vœux");
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/wishes/export");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Export_Voeux_Mobilite_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    window.exportAssignments = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/assignments/export", {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) {
            //     alert("Erreur lors de l'exportation des affectations");
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/assignments/export");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Export_Affectations_Mobilite_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    window.exportPlaces = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/places/export", {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) {
            //     alert("Erreur lors de l'exportation de l'état des places");
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/places/export");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Export_Etat_Places_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    window.openProcedureModal = function () {
        document.getElementById('procedureModal').classList.remove('hidden');
        window.fetchSubmittedStudents();
        window.fetchAssignedStudents();
        window.fetchGlobalFilieres().then(() => window.fetchMobilityQuotas());
    };

