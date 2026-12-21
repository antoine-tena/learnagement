import { callbacks } from './state.js';

let assignmentPollInterval = null;
const ASSIGNMENT_ERROR_KEYS = {
    internal: 'mobility_admin.assignment_error_internal',
    interrupted: 'mobility_admin.assignment_error_interrupted',
};
window.assignedStudentsList = [];
window.chartEtape3 = null;

function startAssignmentPolling() {
    if (assignmentPollInterval) clearInterval(assignmentPollInterval);

    assignmentPollInterval = setInterval(async () => {
        try {
            const response = await fetch('/api.php?path=/university/admin/assignment/status');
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
                    const errorKey = ASSIGNMENT_ERROR_KEYS[status.error_code];
                    alert(tr('mobility_admin.algorithm_error', { detail: errorKey ? tr(errorKey) : status.error }));
                    resetAssignmentUI();
                } else if (status.progress >= 100 || !status.is_running) {
                    clearInterval(assignmentPollInterval);
                    setTimeout(() => {
                        document.getElementById('procedureModal').classList.add('hidden');
                        alert(tr('mobility_admin.algorithm_finished_assignments_saved'));
                        resetAssignmentUI();
                        if (callbacks.refreshAllData) callbacks.refreshAllData();
                    }, 500);
                }
            }
        } catch (e) {
            console.error('Polling error', e);
        }
    }, 500);
}

function resetAssignmentUI() {
    document.getElementById('assignmentActions').classList.remove('hidden');
    document.getElementById('assignmentProgressContainer').classList.add('hidden');
    document.getElementById('assignmentProgressBar').style.width = '0%';
    document.getElementById('assignmentProgressPercent').innerText = '0%';
    document.getElementById('assignmentProgressText').innerText = tr('mobility_admin.starting');
}

export async function runAssignmentExec() {
    const payload = {
        annee_eligible: 4, // Procédure exclusive aux 4ème année
        annee_scolaire: window.schoolYear,
        mobility_quotas: window.mobilityQuotas,
    };

    try {
        const response = await fetch('/api.php?path=/university/admin/assignment/run', {
            method: 'POST',
            body: JSON.stringify(payload),
        });
        // 409 : un calcul tourne déjà (autre onglet, autre personne), la page le suit.
        if (response.status === 409) {
            alert(tr('mobility_admin.assignment_already_running'));
        } else if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        document.getElementById('assignmentActions').classList.add('hidden');
        document.getElementById('assignmentProgressContainer').classList.remove('hidden');

        startAssignmentPolling();
    } catch (error) {
        alert(tr('mobility_admin.connection_error'));
    }
}

export function runAssignmentUI() {
    window.requireConfirmation(
        tr('mobility_admin.you_are_about_to_run'),
        runAssignmentExec
    );
}

export async function fetchAssignedStudents() {
    try {
        const response = await fetch('/api.php?path=/university/admin/mobility/assigned-students');
        if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        if (response.ok) {
            window.assignedStudentsList = await response.json();

            if (typeof Chart !== 'undefined') {
                renderEtape3Chart();
            }
        }
    } catch (error) {
        console.error('Erreur chargement des affectations', error);
    }
}

export async function updateAssignmentStatusExec(idAssignment, newStatus) {
    const confirmationKey = newStatus === 'accepted' ? 'accept' : (newStatus === 'declined' ? 'decline' : 'hold');
    if (!confirm(tr(`mobility_admin.confirm_${confirmationKey}`))) {
        return;
    }

    try {
        const payload = {
            id_assignment: parseInt(idAssignment, 10),
            new_status: newStatus,
        };

        const response = await fetch('/api.php?path=/university/admin/mobility/update-assignment-status', {
            method: 'POST',
            body: JSON.stringify(payload),
        });
        if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        if (response.ok) {
            fetchAssignedStudents(); // Met à jour le graphe
            if (callbacks.refreshAllData) {
                callbacks.refreshAllData(); // Met à jour la liste des étudiants
            }
        } else {
            alert(tr('mobility_admin.error_while_updating'));
        }
    } catch (error) {
        alert(tr('mobility_admin.connection_error'));
    }
}

export function renderEtape3Chart() {
    const ctx = document.getElementById('chartEtape3Status');
    if (!ctx) return;

    let countAcc = 0;
    let countPend = 0;
    let countDec = 0;
    window.assignedStudentsList.forEach((s) => {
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
            labels: [tr('mobility_admin.accepted_plural'), tr('mobility_admin.pending'), tr('mobility_admin.declined_plural')],
            datasets: [{
                data: [countAcc, countPend, countDec],
                backgroundColor: ['#22c55e', '#f59e0b', '#ef4444'],
                borderWidth: 1,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
            },
        },
        plugins: [{
            id: 'textInsideSlices',
            afterDraw(chart) {
                const chartCtx = chart.ctx;
                chart.data.datasets.forEach((dataset, i) => {
                    const meta = chart.getDatasetMeta(i);
                    meta.data.forEach((element, index) => {
                        const data = dataset.data[index];
                        if (data > 0) {
                            chartCtx.save();
                            const centerPoint = element.tooltipPosition();
                            chartCtx.fillStyle = '#ffffff';
                            chartCtx.font = 'bold 14px Arial';
                            chartCtx.textAlign = 'center';
                            chartCtx.textBaseline = 'middle';
                            chartCtx.shadowColor = 'rgba(0,0,0,0.5)';
                            chartCtx.shadowBlur = 4;
                            chartCtx.fillText(data, centerPoint.x, centerPoint.y);
                            chartCtx.restore();
                        }
                    });
                });
            },
        }],
    });
}

export function closeAssignmentPhase() {
    window.requireConfirmation(
        tr('mobility_admin.this_action_will_close_the'),
        async function () {
            try {
                const response = await fetch('/api.php?path=/university/admin/mobility/assignment/close', {
                    method: 'POST',
                });
                if (!response.ok) {
                    throw new Error(`Response status: ${response.status}`);
                }

                alert(tr('mobility_admin.operation_completed_all_pending_assignme'));

                if (callbacks.refreshAllData) {
                    callbacks.refreshAllData();
                }
            } catch (error) {
                console.error(error);
                alert(tr('mobility_admin.error_detail', { detail: error.message }));
            }
        }
    );
}
