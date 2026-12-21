<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?>Gestion des Mobilités — Learnagement<?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<section class="flex flex-col grow relative m-8 gap-6">
<?php require __DIR__ . '/mobility-admin/overview.php'; ?>
<?php require __DIR__ . '/mobility-admin/map-section.php'; ?>
<?php require __DIR__ . '/mobility-admin/universities.php'; ?>
<?php require __DIR__ . '/mobility-admin/street-view-modal.php'; ?>
<?php require __DIR__ . '/mobility-admin/procedure-modal.php'; ?>
<?php require __DIR__ . '/mobility-admin/wishes-modal.php'; ?>
<?php require __DIR__ . '/mobility-admin/quotas-modal.php'; ?>
<?php require __DIR__ . '/mobility-admin/campaign-modal.php'; ?>
<?php require __DIR__ . '/mobility-admin/diagnostics-modal.php'; ?>
<?php require __DIR__ . '/mobility-admin/confirm-action-modal.php'; ?>
</section>
<?php $t->endSlot(); ?>


<?php $t->startSlot('stylesheet'); ?>
<!-- Import Leaflet CSS -->
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
    integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css" />
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css" />
<link rel="stylesheet" href="/theme/mobility-map.css" />
<?php $t->endSlot(); ?>


<?php $t->startSlot('script.top'); ?>
<?php
$googleMapsApiKey = getenv('GOOGLE_MAPS_API_KEY') ?: ($_ENV['GOOGLE_MAPS_API_KEY'] ?? '');
?>
<!-- Import Leaflet JS -->
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
    integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin="">
    </script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>

<!-- Google Maps API pour Street View interactif -->
<script src="https://maps.googleapis.com/maps/api/js?key=<?= urlencode($googleMapsApiKey) ?>&libraries=places"></script>

<!-- Logic map dédiée -->
<script src="/theme/mobility-map-carousel.js"></script>
<script src="/theme/mobility-map-streetview.js"></script>

<!-- ToDo : Déplacer dans un fichier global ex db.js -->

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels@2"></script>

<script>
    window.ENV = {
        //BACKEND_URL: "<?= getenv('INSTANCE_PROTOCOL') . '://' . getenv('BACKEND_PYTHON_DOCKER_URL') ?>",
        //BACKEND_PORT: "<?= getenv('BACKEND_PYTHON_DOCKER_PORT') ?>",
        //USER_TOKEN: "<?= $_SESSION["jwt_token"] ?>",
        USER_ID: "<?= $_SESSION["id"] ?>"
    };
    console.log("Environnement chargé :", window.ENV);
</script>
<?php $t->endSlot(); ?>

<?php $t->startSlot('script.bottom'); ?>
<script type="module" defer>
<?php require __DIR__ . '/mobility-admin/script/map-and-fetch.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/catalog-state.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/wishes-table.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/universities-table.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/university-editing.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/kpis-and-popup.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/new-university.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/map-filters.php'; ?>
<?php require __DIR__ . '/mobility-admin/script/page-listeners.php'; ?>
    window.forceSubmitWishesExec = async function () {
        if (!confirm("Êtes-vous sûr de vouloir forcer la clôture de tous les dossiers de vœux incomplets ?\n\nTous les étudiants ayant fait au moins 1 choix verront leur dossier verrouillé et soumis.")) return;

        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/wishes/force-submit", {
            //     method: 'POST',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     }
            // });
            //
            // if (!response.ok) {
            //     const err = await parseApiError(response);
            //     alert("Erreur: " + err);
            //     return;
            // }

            //ToDo Check
            const response = await fetch("/api.php?path=/university/admin/wishes/force-submit", {
                method: 'POST',
                //body: JSON.stringify(payload),
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            alert("Tous les vœux incomplets ont été clôturés avec succès.");
            refreshAllData();
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    window.mobilityQuotas = [];
    window.globalFilieres = [];

    window.fetchMobilityQuotas = async function () {
        try {

            const params = new URLSearchParams({
                path: '/university/admin/mobility-quotas',
                annee_scolaire: "2025-2026", //FixMe Refactor : années hard coded
            });
            const response = await fetch(`/api.php?${params}`, {
                method: 'GET',
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                window.mobilityQuotas = await response.json();
                window.renderMobilityQuotas();
            }
        } catch (e) {
            console.error("Erreur chargement quotas", e);
        }
    };

    window.saveMobilityQuotas = async function () {
        const newQuotas = [];
        const inputsS8 = document.querySelectorAll('.quota-input-s8');
        const inputsS9 = document.querySelectorAll('.quota-input-s9');
        
        inputsS8.forEach(input => {
            const places = parseInt(input.value, 10);
            if (!isNaN(places) && places > 0) {
                newQuotas.push({ id_filiere: parseInt(input.dataset.filiere, 10), id_semestre: 8, places });
            }
        });
        
        inputsS9.forEach(input => {
            const places = parseInt(input.value, 10);
            if (!isNaN(places) && places > 0) {
                newQuotas.push({ id_filiere: parseInt(input.dataset.filiere, 10), id_semestre: 9, places });
            }
        });

        window.mobilityQuotas = newQuotas;

        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility-quotas", {
            //     method: 'POST',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     },
            //     body: JSON.stringify({ annee_scolaire: "2025-2026", quotas: window.mobilityQuotas })
            // });

            //ToDo Check
            const response = await fetch("/api.php?path=/university/admin/mobility-quotas", {
                method: 'POST',
                body: JSON.stringify({ annee_scolaire: "2025-2026", quotas: window.mobilityQuotas })
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                alert("Quotas sauvegardés avec succès !");
                document.getElementById('quotasModal').classList.add('hidden');
            } else {
                alert("Erreur lors de la sauvegarde des quotas.");
            }
        } catch (e) {
            console.error("Erreur sauvegarde quotas", e);
        }
    };

    window.mobilityQuotas = [];
    window.globalFilieres = [];

    window.fetchGlobalFilieres = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/filieres/", {
            //     headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
            // });

            const response = await fetch("/api.php?path=/filieres");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                window.globalFilieres = await response.json();
                // Removed dropdown populate logic, render will handle the grid
            }
        } catch (e) {
            console.error("Erreur chargement filières", e);
        }
    };

    window.renderMobilityQuotas = function () {
        const tbody = document.getElementById('quotasGridBody');
        if (!tbody || !window.globalFilieres) return;

        if (window.globalFilieres.length === 0) {
            tbody.innerHTML = `<tr><td colspan="3" class="px-4 py-8 text-center text-gray-400 italic">Aucune filière trouvée.</td></tr>`;
            return;
        }

        const sortedFilieres = [...window.globalFilieres].sort((a, b) => String(a.nom_filiere).localeCompare(String(b.nom_filiere)));
        
        let html = '';
        sortedFilieres.forEach(f => {
            const nom = f.nom_filiere || f.nom_long || `Filière ${f.id_filiere}`;
            
            // Find existing quotas for this filiere
            const qS8 = window.mobilityQuotas.find(q => q.id_filiere === f.id_filiere && q.id_semestre === 8);
            const qS9 = window.mobilityQuotas.find(q => q.id_filiere === f.id_filiere && q.id_semestre === 9);
            
            const placesS8 = qS8 ? qS8.places : 0;
            const placesS9 = qS9 ? qS9.places : 0;

            html += `
                <tr class="hover:bg-gray-50 transition">
                    <td class="px-4 py-3 font-semibold text-gray-800">${nom}</td>
                    <td class="px-4 py-3 text-center">
                        <input type="number" min="0" class="quota-input-s8 w-20 text-center text-sm border-gray-300 rounded focus:ring-indigo-500 focus:border-indigo-500" data-filiere="${f.id_filiere}" value="${placesS8}">
                    </td>
                    <td class="px-4 py-3 text-center">
                        <input type="number" min="0" class="quota-input-s9 w-20 text-center text-sm border-gray-300 rounded focus:ring-indigo-500 focus:border-indigo-500" data-filiere="${f.id_filiere}" value="${placesS9}">
                    </td>
                </tr>
            `;
        });
        
        tbody.innerHTML = html;
    };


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

    window.submittedStudentsList = [];

    window.fetchSubmittedStudents = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/submitted-students", {
            //     headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
            // });

            const response = await fetch("/api.php?path=/university/admin/mobility/submitted-students");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                window.submittedStudentsList = await response.json();



                // Populate Filiere Quotas
                // const filieres = [...new Set(window.submittedStudentsList.map(s => s.nom_filiere))].filter(Boolean).sort();
                // const container = document.getElementById('filiereQuotasContainer');
                // if (filieres.length > 0) {
                //     container.innerHTML = '';
                //     filieres.forEach(filiere => {
                //         const id_safe = 'quota_' + filiere.replace(/[^a-zA-Z0-9]/g, '_');
                //         container.innerHTML += `
                //             <div class="bg-white border border-gray-200 rounded p-2 flex flex-col justify-between">
                //                 <label for="${id_safe}" class="text-xs font-semibold text-gray-700 mb-1 truncate" title="${filiere}">${filiere}</label>
                //                 <input type="number" id="${id_safe}" data-filiere="${filiere}" class="filiere-quota-input w-full text-sm border-gray-300 rounded px-2 py-1" value="0" min="0">
                //             </div>
                //         `;
                //     });
                // } else {
                //     container.innerHTML = '<span class="text-xs text-gray-400 italic">Aucune filière trouvée.</span>';
                // }
            }
        } catch (error) {
            console.error("Erreur chargement des étudiants soumis", error);
        }
    };


    window.doublantsArray = [];

    window.addDoublantToList = async function () {
        const idInput = document.getElementById('doublantEtudiantId');
        const scoreInput = document.getElementById('doublantZScore');
        const id = parseInt(idInput.value);
        const score = parseFloat(scoreInput.value);

        if (!id || isNaN(score)) {
            alert('Veuillez renseigner un ID et un score valide.');
            return;
        }

        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/campaign/doublant/" + id, {
            //     headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
            // });
            // if (!response.ok) {
            //     const err = await response.json();
            //     alert("Erreur: " + (err.detail || "Étudiant non valide."));
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/campaign/doublant");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }
            
            const student = await response.json();

            const existingIdx = window.doublantsArray.findIndex(d => d.id_etudiant === id);
            if (existingIdx !== -1) {
                window.doublantsArray[existingIdx].z_score = score;
            } else {
                window.doublantsArray.push({ 
                    id_etudiant: id, 
                    z_score: score,
                    nom: student.nom,
                    prenom: student.prenom,
                    filiere: student.nom_filiere
                });
            }

            idInput.value = '';
            scoreInput.value = '';
            window.renderDoublantsList();
        } catch (error) {
            console.error("Erreur vérification doublant", error);
            alert("Erreur lors de la vérification de l'étudiant.");
        }
    };

    window.removeDoublant = function (id) {
        window.doublantsArray = window.doublantsArray.filter(d => d.id_etudiant !== id);
        window.renderDoublantsList();
    };

    window.renderDoublantsList = function () {
        const ul = document.getElementById('doublantsList');
        const header = document.getElementById('doublantsHeader');
        const countSpan = document.getElementById('doublantsCount');
        const filiereCounters = document.getElementById('doublantsFiliereCounters');

        if (window.doublantsArray.length > 0) {
            header.classList.remove('hidden');
            countSpan.textContent = window.doublantsArray.length + (window.doublantsArray.length > 1 ? ' Total' : ' Total');
            
            // Calculer les compteurs par filière
            const filieresCount = {};
            window.doublantsArray.forEach(d => {
                filieresCount[d.filiere] = (filieresCount[d.filiere] || 0) + 1;
            });
            
            const colors = [
                {bg: 'bg-indigo-50', text: 'text-indigo-800', border: 'border-indigo-200', badge: 'bg-indigo-100 text-indigo-800 border-indigo-200'},
                {bg: 'bg-emerald-50', text: 'text-emerald-800', border: 'border-emerald-200', badge: 'bg-emerald-100 text-emerald-800 border-emerald-200'},
                {bg: 'bg-amber-50', text: 'text-amber-800', border: 'border-amber-200', badge: 'bg-amber-100 text-amber-800 border-amber-200'},
                {bg: 'bg-rose-50', text: 'text-rose-800', border: 'border-rose-200', badge: 'bg-rose-100 text-rose-800 border-rose-200'},
                {bg: 'bg-fuchsia-50', text: 'text-fuchsia-800', border: 'border-fuchsia-200', badge: 'bg-fuchsia-100 text-fuchsia-800 border-fuchsia-200'},
                {bg: 'bg-cyan-50', text: 'text-cyan-800', border: 'border-cyan-200', badge: 'bg-cyan-100 text-cyan-800 border-cyan-200'}
            ];
            
            const filiereColorsMap = {};
            let colorIndex = 0;
            const getFiliereColor = (filiereName) => {
                if (!filiereName) return colors[0];
                if (!filiereColorsMap[filiereName]) {
                    filiereColorsMap[filiereName] = colors[colorIndex % colors.length];
                    colorIndex++;
                }
                return filiereColorsMap[filiereName];
            };

            // Afficher les petits compteurs
            filiereCounters.innerHTML = Object.entries(filieresCount).map(([filiere, count]) => {
                const c = getFiliereColor(filiere);
                return `<span class="${c.badge} text-xs font-bold px-2.5 py-1 rounded shadow-sm border">${filiere || 'N/A'}: ${count}</span>`;
            }).join('');

            ul.innerHTML = window.doublantsArray.map(d => {
                const c = getFiliereColor(d.filiere);
                return `
                <li class="flex items-center justify-between gap-2 p-2.5 rounded-lg border ${c.bg} ${c.border} shadow-sm transition-all hover:shadow-md">
                    <div class="flex-1 min-w-0">
                        <div class="text-xs font-bold text-gray-800 truncate" title="${d.nom} ${d.prenom}">${d.nom} ${d.prenom}</div>
                        <div class="text-[10px] text-gray-600 mt-0.5 flex items-center gap-1.5">
                            <span class="bg-white px-1 py-0.5 rounded font-medium border border-gray-200">ID: ${d.id_etudiant}</span>
                            <span class="truncate font-bold text-xs ${c.text}">${d.filiere}</span>
                        </div>
                    </div>
                    <div class="flex items-center gap-2">
                        <div class="text-right">
                            <div class="text-[8px] uppercase font-bold text-gray-400 tracking-wider mb-0.5" title="Moyenne Centrée Réduite">MCR</div>
                            <div class="text-[11px] font-bold text-blue-700 bg-blue-50 border border-blue-100 px-1.5 py-0.5 rounded">${parseFloat(d.z_score).toFixed(2)}</div>
                        </div>
                        <button type="button" onclick="window.removeDoublant(${d.id_etudiant})" class="flex-shrink-0 w-6 h-6 rounded-full bg-red-50 text-red-500 hover:bg-red-500 hover:text-white flex items-center justify-center transition-colors focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-1" title="Retirer cet étudiant">
                            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"></path></svg>
                        </button>
                    </div>
                </li>`;
            }).join('');

        } else {
            header.classList.add('hidden');
            ul.innerHTML = '';
        }
    };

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

    // --- Validation manuelle des affectations (Etape 3) ---
    window.assignedStudentsList = [];

    window.fetchAssignedStudents = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/assigned-students", {
            //     headers: { "Authorization": `Bearer ${window.ENV.USER_TOKEN}` }
            // });

            const response = await fetch("/api.php?path=/university/admin/mobility/assigned-students");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                window.assignedStudentsList = await response.json();



                if (typeof Chart !== 'undefined') {
                    window.renderEtape3Chart();
                }
            }
        } catch (error) {
            console.error("Erreur chargement des affectations", error);
        }
    };

    window.updateAssignmentStatusExec = async function (id_assignment, new_status) {
        let actionStr = new_status === 'accepted' ? 'accepter' : (new_status === 'declined' ? 'refuser' : 'mettre en attente');
        if (!confirm(`Êtes-vous sûr de vouloir ${actionStr} cette affectation ?`)) {
            return;
        }

        try {
            const payload = {
                id_assignment: parseInt(id_assignment, 10),
                new_status: new_status
            };
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/update-assignment-status", {
            //     method: 'POST',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
            //         "Content-Type": "application/json"
            //     },
            //     body: JSON.stringify(payload)
            // });

            //ToDo Check
            const response = await fetch("/api.php?path=/university/admin/mobility/update-assignment-status", {
                method: 'POST',
                body: JSON.stringify(payload)
            });
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            if (response.ok) {
                window.fetchAssignedStudents(); // Met à jour le graphe
                if (typeof refreshAllData === 'function') {
                    refreshAllData(); // Met à jour la liste des étudiants
                }
            } else {
                alert("Erreur lors de la mise à jour.");
            }
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    window.chartEtape3 = null;

    window.renderEtape3Chart = function () {
        const ctx = document.getElementById('chartEtape3Status');
        if (!ctx) return;

        let countAcc = 0, countPend = 0, countDec = 0;
        window.assignedStudentsList.forEach(s => {
            if (s.status === 'accepted') countAcc++;
            else if (s.status === 'declined') countDec++;
            else countPend++;
        });

        if (window.chartEtape3) {
            window.chartEtape3.destroy();
        }

        window.chartEtape3 = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Acceptés', 'En attente', 'Refusés'],
                datasets: [{
                    data: [countAcc, countPend, countDec],
                    backgroundColor: ['#22c55e', '#f59e0b', '#ef4444'],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } }
                }
            },
            plugins: [{
                id: 'textInsideSlices',
                afterDraw: function (chart) {
                    const ctx = chart.ctx;
                    chart.data.datasets.forEach((dataset, i) => {
                        const meta = chart.getDatasetMeta(i);
                        meta.data.forEach((element, index) => {
                            const data = dataset.data[index];
                            if (data > 0) {
                                ctx.save();
                                const centerPoint = element.tooltipPosition();
                                ctx.fillStyle = '#ffffff';
                                ctx.font = 'bold 14px Arial';
                                ctx.textAlign = 'center';
                                ctx.textBaseline = 'middle';
                                // Slight text shadow for better readability
                                ctx.shadowColor = 'rgba(0,0,0,0.5)';
                                ctx.shadowBlur = 4;
                                ctx.fillText(data, centerPoint.x, centerPoint.y);
                                ctx.restore();
                            }
                        });
                    });
                }
            }]
        });
    };

    window.exportAssignedData = async function (status) {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/assigned-students/export/" + status, {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) {
            //     alert("Erreur lors de l'exportation des données.");
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/mobility/assigned-students/export/" + status);
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Export_Affectations_${status}_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    window.exportUnassignedData = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/unassigned-students/export", {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) {
            //     alert("Erreur lors de l'exportation des données des non affectés.");
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/mobility/unassigned-students/export");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Export_Non_Affectes_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    // Security Logic for Critical Actions
    let currentActionCallback = null;
    let expectedCode = "";

    window.requireConfirmation = function (description, callback) {
        const modal = document.getElementById('confirmActionModal');
        const descEl = document.getElementById('confirmActionDescription');
        const codeDisplay = document.getElementById('confirmActionCodeDisplay');
        const codeInput = document.getElementById('confirmActionCodeInput');
        const btnConfirm = document.getElementById('confirmActionButton');

        // Generate random 6 character alphanumeric code
        expectedCode = Math.random().toString(36).substring(2, 8).toUpperCase();

        descEl.textContent = description;
        codeDisplay.textContent = expectedCode;
        codeInput.value = "";
        btnConfirm.disabled = true;
        btnConfirm.classList.add('opacity-50', 'cursor-not-allowed');

        currentActionCallback = callback;
        modal.classList.remove('hidden');

        setTimeout(() => codeInput.focus(), 100);
    };

    document.getElementById('confirmActionCodeInput').addEventListener('input', function (e) {
        const val = e.target.value.trim().toUpperCase();
        const btnConfirm = document.getElementById('confirmActionButton');
        if (val === expectedCode) {
            btnConfirm.disabled = false;
            btnConfirm.classList.remove('opacity-50', 'cursor-not-allowed');
        } else {
            btnConfirm.disabled = true;
            btnConfirm.classList.add('opacity-50', 'cursor-not-allowed');
        }
    });

    document.getElementById('confirmActionButton').addEventListener('click', function () {
        if (!document.getElementById('confirmActionButton').disabled && currentActionCallback) {
            document.getElementById('confirmActionModal').classList.add('hidden');
            currentActionCallback();
        }
    });

    window.forceSubmitWishesUI = function () {
        window.requireConfirmation(
            "Vous êtes sur le point de clôturer définitivement toutes les soumissions de vœux. Tous les étudiants ayant fait au moins 1 choix verront leur dossier verrouillé.",
            window.forceSubmitWishesExec
        );
    };

    window.runAssignmentUI = function () {
        window.requireConfirmation(
            "Vous êtes sur le point de lancer l'algorithme d'affectation automatique. Ceci écrase les affectations précédentes non validées.",
            window.runAssignmentExec
        );
    };

    // Diagnostics Logic
    window.exportDiagnosticData = async function (category) {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/diagnostics/export/" + category, {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) {
            //     alert("Erreur lors de l'exportation des données de diagnostique");
            //     return;
            // }

            const response = await fetch("/api.php?path=/university/admin/mobility/diagnostics/export/" + category);
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Export_Mobilite_Stats_${category}_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            alert("Erreur de connexion.");
        }
    };

    let chartGlobal = null;
    let chartWishes = null;
    let chartDist = null;

    window.toggleWishesModal = function () {
        const modal = document.getElementById('wishesModal');
        modal.classList.toggle('hidden');
    };

    window.toggleDiagnostics = function () {
        const modal = document.getElementById('diagnosticsModal');
        if (modal.classList.contains('hidden')) {
            modal.classList.remove('hidden');
            window.loadDiagnostics();
        } else {
            modal.classList.add('hidden');
        }
    };

    window.loadDiagnostics = async function () {
        try {
            // const response = await fetch(window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT + "/university/admin/mobility/diagnostics", {
            //     method: 'GET',
            //     headers: {
            //         "Authorization": `Bearer ${window.ENV.USER_TOKEN}`
            //     }
            // });
            // if (!response.ok) return;

            const response = await fetch("/api.php?path=/university/admin/mobility/diagnostics");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            const data = await response.json();

            if (chartGlobal) chartGlobal.destroy();
            if (chartWishes) chartWishes.destroy();
            if (chartDist) chartDist.destroy();

            // 1. Graphe Global (Pie Chart)
            const ctxGlobal = document.getElementById('chartGlobalStatus').getContext('2d');
            chartGlobal = new Chart(ctxGlobal, {
                type: 'pie',
                data: {
                    labels: ['Mobilités déjà validées', 'Mobilités non validées'],
                    datasets: [{
                        data: [data.validated_mobility, data.remaining_students],
                        backgroundColor: ['#3b82f6', '#9ca3af'], // blue, gray
                        borderWidth: (data.validated_mobility > 0 && data.remaining_students > 0) ? 1 : 0
                    }]
                },
                plugins: [ChartDataLabels],
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
                        datalabels: {
                            color: '#ffffff',
                            font: { weight: 'bold', size: 14 },
                            formatter: function (value) {
                                return value > 0 ? value : null;
                            }
                        }
                    }
                }
            });

            // 2. Graphe Avancement (Pie Chart)
            const ctxWishes = document.getElementById('chartWishesStatus').getContext('2d');
            let activeWishesSlices = [data.wishes_submitted, data.wishes_in_progress, data.retardataires].filter(v => v > 0).length;
            chartWishes = new Chart(ctxWishes, {
                type: 'pie',
                data: {
                    labels: ['Vœux soumis', 'En cours (non soumis)', 'Retardataires (0 vœu)'],
                    datasets: [{
                        data: [data.wishes_submitted, data.wishes_in_progress, data.retardataires],
                        backgroundColor: ['#22c55e', '#f59e0b', '#ef4444'], // green, amber, red
                        borderWidth: activeWishesSlices > 1 ? 1 : 0
                    }]
                },
                plugins: [ChartDataLabels],
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
                        datalabels: {
                            color: '#ffffff',
                            font: { weight: 'bold', size: 14 },
                            formatter: function (value) {
                                return value > 0 ? value : null;
                            }
                        }
                    }
                }
            });

            // 3. Graphe Distribution (Bar Chart)
            const ctxDist = document.getElementById('chartWishesDistribution').getContext('2d');
            const dist = data.wishes_distribution;
            chartDist = new Chart(ctxDist, {
                type: 'bar',
                data: {
                    labels: ['1 vœu', '2 vœux', '3 vœux', '4 vœux', '5 vœux'],
                    datasets: [{
                        label: 'Nombre d\'étudiants',
                        data: [dist["1"], dist["2"], dist["3"], dist["4"], dist["5"]],
                        backgroundColor: '#6366f1', // indigo
                        borderRadius: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: { beginAtZero: true, ticks: { stepSize: 1 } }
                    },
                    plugins: {
                        legend: { display: false }
                    }
                }
            });

        } catch (error) {
            console.error("Erreur lors du chargement des diagnostiques:", error);
        }
    };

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

</script>
<?php $t->endSlot(); ?>