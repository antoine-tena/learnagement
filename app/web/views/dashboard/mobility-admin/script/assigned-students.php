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

