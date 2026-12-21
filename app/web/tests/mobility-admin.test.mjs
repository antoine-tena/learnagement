import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

globalThis.window = globalThis;
// La page donne au JavaScript la section `js` du dictionnaire, ici en français.
globalThis.__LEARNAGEMENT_I18N__ = JSON.parse(readFileSync(new URL('../locales/fr.json', import.meta.url), 'utf8')).js;
await import('../scripts/i18n.js');

const { computeKpis, isRecentSubmission, refreshKpis } = await import('../scripts/mobility-admin/kpis.js');
const { DEFAULT_FILTERS, filterDashboardRows, readDashboardFilters, resetDashboardFilters } = await import(
    '../scripts/mobility-admin/filters.js'
);
const {
    assignmentBadge,
    getDashboardRows,
    renderDashboardTable,
    statusBadge,
    toggleWishDetails,
} = await import('../scripts/mobility-admin/wishes_table.js');
const {
    exportAssignedData,
    exportAssignments,
    exportDiagnosticData,
    exportPlaces,
    exportUnassignedData,
    exportWishes,
} = await import('../scripts/mobility-admin/exports.js');
const { expandedStudentRows, submittedWishesByStudent, universitiesById } = await import(
    '../scripts/mobility-admin/state.js'
);

const REFERENCE_DATE = new Date('2026-03-10T12:00:00Z');
const RECENT_SUBMISSION_ISO = '2026-03-08T10:00:00Z';
const OLD_SUBMISSION_ISO = '2026-02-01T10:00:00Z';

function createFakeDom(initialValues = {}) {
    const elements = new Map();
    const getElement = (id) => {
        if (!elements.has(id)) {
            elements.set(id, { id, value: initialValues[id] ?? '', innerText: '', innerHTML: '' });
        }
        return elements.get(id);
    };
    const appendedAnchors = [];
    globalThis.document = {
        getElementById: getElement,
        createElement: (tag) => ({ tag, style: {}, href: '', download: '', clicked: false, click() { this.clicked = true; } }),
        body: { appendChild: (node) => appendedAnchors.push(node) },
    };
    return { elements, appendedAnchors };
}

function seedAdminState() {
    submittedWishesByStudent.clear();
    universitiesById.clear();
    expandedStudentRows.clear();

    universitiesById.set('101', { id_partner_university: 101, name: 'TU Munich', country: 'Allemagne', code: 'TUM' });
    universitiesById.set('102', { id_partner_university: 102, name: 'KTH Stockholm', country: 'Suède', code: 'KTH' });

    submittedWishesByStudent.set(1, {
        student: {
            id_etudiant: 1,
            prenom: 'Etudiant',
            nom: 'Un',
            mail: 'etudiant-un@example.test',
            submission_date: RECENT_SUBMISSION_ISO,
            assignment_status: 'accepted',
            id_assignment: 55,
            filiere_nom: 'IDU',
        },
        wishes: [
            { id_wish: 11, id_partner_university: 102, priority: 2, id_semestre: 8 },
            { id_wish: 10, id_partner_university: 101, priority: 1, id_semestre: 8 },
        ],
    });
    submittedWishesByStudent.set(2, {
        student: {
            id_etudiant: 2,
            prenom: 'Etudiant',
            nom: 'Deux',
            mail: 'etudiant-deux@example.test',
            submission_date: OLD_SUBMISSION_ISO,
            assignment_status: null,
            id_assignment: null,
            filiere_nom: 'BAT',
        },
        wishes: [{ id_wish: 12, id_partner_university: 101, priority: 1, id_semestre: 9 }],
    });
    submittedWishesByStudent.set(3, {
        student: {
            id_etudiant: 3,
            prenom: 'Etudiant',
            nom: 'Trois',
            mail: 'etudiant-trois@example.test',
            submission_date: null,
            assignment_status: null,
            id_assignment: null,
            filiere_nom: 'IDU',
        },
        wishes: [],
    });
}

test('kpis : calcule les indicateurs et la fenêtre des 7 derniers jours', () => {
    assert.equal(isRecentSubmission(new Date(RECENT_SUBMISSION_ISO), REFERENCE_DATE), true);
    assert.equal(isRecentSubmission(new Date(OLD_SUBMISSION_ISO), REFERENCE_DATE), false);
    assert.equal(isRecentSubmission(null, REFERENCE_DATE), false);

    seedAdminState();
    const dom = createFakeDom();
    const metrics = refreshKpis(REFERENCE_DATE);

    assert.deepEqual(metrics, {
        submittedCount: 2,
        incompleteCount: 1,
        targetedUniversitiesCount: 2,
        recentCount: 1,
    });
    assert.equal(dom.elements.get('kpiStudents').innerText, '2');
    assert.equal(dom.elements.get('kpiIncomplete').innerText, '1');
    assert.equal(dom.elements.get('kpiUniversities').innerText, '2');
    assert.equal(dom.elements.get('kpiRecent').innerText, '1');
    assert.deepEqual(computeKpis([], REFERENCE_DATE), {
        submittedCount: 0,
        incompleteCount: 0,
        targetedUniversitiesCount: 0,
        recentCount: 0,
    });
});

test('filtres : filtre par filière, statut, affectation et recherche textuelle', () => {
    seedAdminState();
    const rows = getDashboardRows();

    const byFiliere = filterDashboardRows(rows, { ...DEFAULT_FILTERS, filiere: 'IDU' }, universitiesById);
    assert.deepEqual(
        byFiliere.map((row) => row.studentId),
        [1, 3]
    );

    const byStatus = filterDashboardRows(rows, { ...DEFAULT_FILTERS, dossierStatus: 'retardataire' }, universitiesById);
    assert.deepEqual(
        byStatus.map((row) => row.studentId),
        [3]
    );

    const byAssignment = filterDashboardRows(rows, { ...DEFAULT_FILTERS, assignmentStatus: 'accepted' }, universitiesById);
    assert.deepEqual(
        byAssignment.map((row) => row.studentId),
        [1]
    );

    const byCountry = filterDashboardRows(rows, { ...DEFAULT_FILTERS, query: 'suède' }, universitiesById);
    assert.deepEqual(
        byCountry.map((row) => row.studentId),
        [1]
    );
});

test('filtres : lit et réinitialise les champs du DOM', () => {
    const dom = createFakeDom({
        wishesSearch: '  Munich ',
        dossierStatusFilter: 'complet',
        assignmentStatusFilter: 'accepted',
        wishesFiliereFilter: 'IDU',
        filiereSelect: 'IDU',
        semestreSelect: 'S8',
        noteMinRange: 12,
    });

    assert.deepEqual(readDashboardFilters(), {
        query: 'munich',
        dossierStatus: 'complet',
        assignmentStatus: 'accepted',
        filiere: 'IDU',
    });

    resetDashboardFilters();
    assert.equal(dom.elements.get('wishesSearch').value, DEFAULT_FILTERS.query);
    assert.equal(dom.elements.get('dossierStatusFilter').value, DEFAULT_FILTERS.dossierStatus);
    assert.equal(dom.elements.get('assignmentStatusFilter').value, DEFAULT_FILTERS.assignmentStatus);
    assert.equal(dom.elements.get('wishesFiliereFilter').value, DEFAULT_FILTERS.filiere);
    assert.equal(dom.elements.get('semestreSelect').value, DEFAULT_FILTERS.semester);
    assert.equal(dom.elements.get('noteMinValue').innerText, DEFAULT_FILTERS.minGrade);
});

test('tableau : trie les vœux par priorité, rend les badges et déplie les détails', () => {
    seedAdminState();
    const rows = getDashboardRows();
    assert.deepEqual(
        rows[0].wishes.map((wish) => wish.id_partner_university),
        [101, 102]
    );
    assert.equal(statusBadge('complet').label, 'Complet');
    assert.equal(statusBadge('retardataire').label, 'Retardataire');
    assert.equal(statusBadge('incomplet').label, 'Incomplet');
    assert.equal(assignmentBadge('accepted').label, 'Accepté');
    assert.equal(assignmentBadge(null).label, 'Non affecté');

    const dom = createFakeDom({
        wishesSearch: '',
        dossierStatusFilter: 'tous',
        assignmentStatusFilter: 'tous',
        wishesFiliereFilter: 'toutes',
    });
    renderDashboardTable();
    assert.equal(dom.elements.get('wishesResultsCount').innerText, '3 resultats');
    assert.match(dom.elements.get('wishesTableBody').innerHTML, /Etudiant Un/);

    toggleWishDetails(1);
    assert.match(dom.elements.get('wishesTableBody').innerHTML, /TU Munich/);
    assert.match(dom.elements.get('wishesTableBody').innerHTML, /KTH Stockholm/);
});

test('exports : appelle les routes proxy attendues et déclenche le téléchargement xlsx', async () => {
    const dom = createFakeDom();
    const fetchedUrls = [];
    let revokedCount = 0;
    globalThis.window.URL = {
        createObjectURL: () => 'blob:mock-export',
        revokeObjectURL: () => {
            revokedCount += 1;
        },
    };
    globalThis.fetch = async (url) => {
        fetchedUrls.push(url);
        return { ok: true, status: 200, blob: async () => ({ size: 1 }) };
    };

    await exportWishes();
    await exportAssignments();
    await exportPlaces();
    await exportAssignedData('accepted');
    await exportUnassignedData();
    await exportDiagnosticData('filieres');

    assert.deepEqual(fetchedUrls, [
        '/api.php?path=/university/admin/wishes/export',
        '/api.php?path=/university/admin/assignments/export',
        '/api.php?path=/university/admin/places/export',
        '/api.php?path=/university/admin/mobility/assigned-students/export/accepted',
        '/api.php?path=/university/admin/mobility/unassigned-students/export',
        '/api.php?path=/university/admin/mobility/diagnostics/export/filieres',
    ]);
    assert.equal(dom.appendedAnchors.length, 6);
    assert.equal(revokedCount, 6);
    assert.ok(dom.appendedAnchors.every((anchor) => anchor.clicked && anchor.download.endsWith('.xlsx')));
});
