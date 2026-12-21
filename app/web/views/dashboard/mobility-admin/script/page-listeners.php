    document.getElementById('wishesSearch').addEventListener('input', renderDashboardTable);
    document.getElementById('dossierStatusFilter').addEventListener('change', renderDashboardTable);
    const assignmentStatusFilterElem = document.getElementById('assignmentStatusFilter');
    if (assignmentStatusFilterElem) assignmentStatusFilterElem.addEventListener('change', renderDashboardTable);
    const wishesFiliereFilter = document.getElementById('wishesFiliereFilter');
    if (wishesFiliereFilter) wishesFiliereFilter.addEventListener('change', renderDashboardTable);
    document.getElementById('filiereSelect').addEventListener('change', updateMap);
    document.getElementById('universityAdminSearch').addEventListener('input', renderUniversitiesAdminTable);
    document.getElementById('addUniversityRowBtn').addEventListener('click', () => {
        const panel = document.getElementById('addUniversityPanel');
        panel.classList.toggle('hidden');
    });
    document.getElementById('cancelAddUniversityBtn').addEventListener('click', () => {
        document.getElementById('addUniversityPanel').classList.add('hidden');
    });

    document.getElementById('saveNewUniversityBtn').addEventListener('click', window.saveNewUniversity);
    document.getElementById('resetDashboardFilters').addEventListener('click', () => {
        document.getElementById('wishesSearch').value = '';
        document.getElementById('dossierStatusFilter').value = 'tous';
        if (document.getElementById('assignmentStatusFilter')) document.getElementById('assignmentStatusFilter').value = 'tous';
        if (document.getElementById('wishesFiliereFilter')) document.getElementById('wishesFiliereFilter').value = 'toutes';
        document.getElementById('filiereSelect').value = 'toutes';
        document.getElementById('semestreSelect').value = 'Tous';
        document.getElementById('noteMinRange').value = 20;
        document.getElementById('noteMinValue').innerText = 20;
        renderDashboardTable();
        updateMap();
    });

    await refreshAllData();
    resetAddUniversityForm();

