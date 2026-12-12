export const DEFAULT_FILTERS = Object.freeze({
    query: '',
    dossierStatus: 'tous',
    assignmentStatus: 'tous',
    filiere: 'toutes',
    mapFiliere: 'toutes',
    semester: 'Tous',
    minGrade: 20,
});

const UNASSIGNED_STATUS = 'none';

export function readDashboardFilters() {
    const assignmentElement = document.getElementById('assignmentStatusFilter');
    const filiereElement = document.getElementById('wishesFiliereFilter');
    return {
        query: (document.getElementById('wishesSearch').value || '').trim().toLowerCase(),
        dossierStatus: document.getElementById('dossierStatusFilter').value,
        assignmentStatus: assignmentElement ? assignmentElement.value : DEFAULT_FILTERS.assignmentStatus,
        filiere: filiereElement ? filiereElement.value : DEFAULT_FILTERS.filiere,
    };
}

function buildRowSearchText(row, universitiesById) {
    const universityLabels = row.wishes.map((wish) => {
        const universityId = String(wish.id_partner_university || '');
        const university = universitiesById.get(universityId);
        return university ? `${university.name} ${university.country || ''}` : wish.university_name || '';
    });
    return [row.fullname, row.email, ...universityLabels].join(' ').toLowerCase();
}

export function filterDashboardRows(rows, filters, universitiesById) {
    return rows.filter((row) => {
        if (filters.filiere !== DEFAULT_FILTERS.filiere && row.filiere !== filters.filiere) {
            return false;
        }
        if (filters.assignmentStatus !== DEFAULT_FILTERS.assignmentStatus) {
            const currentStatus = row.assignmentStatus || UNASSIGNED_STATUS;
            if (currentStatus !== filters.assignmentStatus) return false;
        }
        if (filters.dossierStatus !== DEFAULT_FILTERS.dossierStatus && row.status !== filters.dossierStatus) {
            return false;
        }
        if (filters.query && !buildRowSearchText(row, universitiesById).includes(filters.query)) {
            return false;
        }
        return true;
    });
}

export function resetDashboardFilters() {
    document.getElementById('wishesSearch').value = DEFAULT_FILTERS.query;
    document.getElementById('dossierStatusFilter').value = DEFAULT_FILTERS.dossierStatus;
    const assignmentElement = document.getElementById('assignmentStatusFilter');
    if (assignmentElement) assignmentElement.value = DEFAULT_FILTERS.assignmentStatus;
    const filiereElement = document.getElementById('wishesFiliereFilter');
    if (filiereElement) filiereElement.value = DEFAULT_FILTERS.filiere;
    document.getElementById('filiereSelect').value = DEFAULT_FILTERS.mapFiliere;
    document.getElementById('semestreSelect').value = DEFAULT_FILTERS.semester;
    document.getElementById('noteMinRange').value = DEFAULT_FILTERS.minGrade;
    document.getElementById('noteMinValue').innerText = DEFAULT_FILTERS.minGrade;
}
