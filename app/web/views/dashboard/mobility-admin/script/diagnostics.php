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

