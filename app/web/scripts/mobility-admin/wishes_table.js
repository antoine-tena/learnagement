import { filterDashboardRows, readDashboardFilters } from './filters.js';
import {
    callbacks,
    escapeHtml,
    expandedStudentRows,
    formatDateFR,
    submittedWishesByStudent,
    universitiesById,
} from './state.js';

const DEFAULT_WISH_PRIORITY = 99;
const MAX_DISPLAYED_WISHES = 5;
const MAX_INITIALS_LENGTH = 3;

export function getDashboardRows() {
    return Array.from(submittedWishesByStudent.values()).map((entry) => {
        const wishes = [...entry.wishes].sort(
            (first, second) => (first.priority || DEFAULT_WISH_PRIORITY) - (second.priority || DEFAULT_WISH_PRIORITY)
        );
        const submissionDate = entry.student.submission_date ? new Date(entry.student.submission_date) : null;
        const isSubmitted =
            Boolean(entry.student.submission_date) &&
            entry.student.submission_date !== 'null' &&
            entry.student.submission_date !== 'None';
        let status = 'incomplet';
        if (isSubmitted && wishes.length >= 1) {
            status = 'complet';
        } else if (wishes.length === 0) {
            status = 'retardataire';
        }

        return {
            studentId: entry.student.id_etudiant,
            fullname: `${entry.student.prenom || ''} ${entry.student.nom || ''}`.trim(),
            email: entry.student.mail || '',
            submissionDate,
            submissionDateText: formatDateFR(entry.student.submission_date),
            wishes,
            wishesCount: wishes.length,
            status,
            isSubmitted,
            assignmentStatus: entry.student.assignment_status,
            assignmentId: entry.student.id_assignment,
            filiere: entry.student.filiere_nom || tr('mobility_admin.not_provided_2'),
        };
    });
}

export function statusBadge(status) {
    if (status === 'complet') {
        return { label: tr('mobility_admin.complete'), className: 'bg-green-100 text-green-700' };
    }
    if (status === 'retardataire') {
        return { label: tr('mobility_admin.late'), className: 'bg-red-100 text-red-700' };
    }
    return { label: tr('mobility_admin.incomplete'), className: 'bg-yellow-100 text-yellow-700' };
}

export function assignmentBadge(status) {
    if (status === 'accepted') return { label: tr('mobility_admin.accepted'), className: 'bg-green-100 text-green-700' };
    if (status === 'declined') return { label: tr('mobility_admin.declined'), className: 'bg-red-100 text-red-700' };
    if (status === 'pending') return { label: tr('mobility_admin.pending'), className: 'bg-yellow-100 text-yellow-700' };
    return { label: tr('mobility_admin.not_assigned'), className: 'bg-gray-100 text-gray-500' };
}

export function toggleWishDetails(studentId) {
    const key = String(studentId);
    if (expandedStudentRows.has(key)) {
        expandedStudentRows.delete(key);
    } else {
        expandedStudentRows.add(key);
    }
    renderDashboardTable();
}

function getStudentInitials(fullname) {
    return (
        fullname
            .split(' ')
            .filter(Boolean)
            .map((word) => word[0].toUpperCase())
            .join('')
            .slice(0, MAX_INITIALS_LENGTH) || 'NA'
    );
}

function renderWishCard(wish, index) {
    const wishId = String(wish.id_partner_university || '');
    const university = universitiesById.get(wishId);
    const wishName = university ? university.name : wish.university_name || tr('mobility_admin.university_number', { id: wishId });
    const wishCountry = university ? university.country : wish.university_country || '';
    const wishCode = university ? university.code : wish.university_code || '';
    const semesterPrefix = wish.id_semestre ? `[S${wish.id_semestre}] ` : '';

    return `
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-lg border border-gray-200 bg-white p-3">
            <div class="min-w-0">
                <div class="text-sm font-semibold text-gray-900">#${Number(index) + 1} - ${escapeHtml(semesterPrefix)}${escapeHtml(wishName)}</div>
                <div class="text-xs text-gray-500">${escapeHtml(wishCountry)} - ${escapeHtml(wishCode || '')}</div>
            </div>
            <button type="button" class="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg text-blue-700 bg-blue-50 hover:bg-blue-100 transition shrink-0" onclick="window.scrollToUniversityOnMap('${Number(wishId)}')">${tr('mobility_admin.view_on_the_map')}</button>
        </div>
    `;
}

function renderAssignmentCell(row) {
    const assignBadge = assignmentBadge(row.assignmentStatus);
    const statusSelect = row.assignmentId
        ? `<select class="text-xs border-gray-300 rounded focus:ring-blue-500 focus:border-blue-500 bg-gray-50 py-1" onchange="if(this.value) window.updateAssignmentStatusExec('${Number(row.assignmentId)}', this.value); this.value=''">
                <option value="" disabled selected>${tr('mobility_admin.change')}</option>
                <option value="accepted">${tr('mobility_admin.accept')}</option>
                <option value="declined">${tr('mobility_admin.decline')}</option>
                <option value="pending">${tr('mobility_admin.pending')}</option>
           </select>`
        : '';
    return `
        <div class="flex items-center gap-2">
            <span class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold ${escapeHtml(assignBadge.className)}">${escapeHtml(assignBadge.label)}</span>
            ${statusSelect}
        </div>
    `;
}

function renderExpandedWishesRow(row) {
    const wishCards = row.wishes.slice(0, MAX_DISPLAYED_WISHES).map(renderWishCard).join('');
    return `
        <tr class="bg-gray-50">
            <td colspan="8" class="px-6 py-4">
                <div class="space-y-2">${wishCards || `<div class="text-sm text-gray-500">${tr('mobility_admin.no_wish_recorded')}</div>`}</div>
            </td>
        </tr>
    `;
}

function renderStudentTableRow(row) {
    const badge = statusBadge(row.status);
    const studentRowKey = String(row.studentId || '');
    const isExpanded = expandedStudentRows.has(studentRowKey);
    const cancelBtn = row.isSubmitted
        ? `<button type="button" class="inline-flex items-center justify-center px-2 py-1 bg-red-50 text-red-600 hover:bg-red-100 hover:text-red-700 border border-red-200 rounded text-xs font-semibold transition shadow-sm" onclick="window.resetStudentWishes('${Number(row.studentId)}')" title="${tr('mobility_admin.cancel_the_submission')}">${tr('mobility_admin.cancel')}</button>`
        : '';

    return `
        <tr class="hover:bg-gray-100 transition">
            <td class="px-6 py-4"><div class="flex items-center gap-3">
                <div class="w-9 h-9 rounded-full bg-blue-100 flex items-center justify-center shrink-0"><span class="text-xs font-bold text-blue-600">${escapeHtml(getStudentInitials(row.fullname))}</span></div>
                <div><div class="font-semibold text-gray-900">${escapeHtml(row.fullname || tr('mobility_admin.student'))}</div><div class="text-xs text-gray-500">${escapeHtml(row.email || '-')}</div></div>
            </div></td>
            <td class="px-6 py-4 whitespace-nowrap text-gray-700">${escapeHtml(row.studentId || '-')}</td>
            <td class="px-6 py-4 whitespace-nowrap text-gray-700 font-medium">${escapeHtml(row.filiere || '-')}</td>
            <td class="px-6 py-4 whitespace-nowrap text-gray-600">${escapeHtml(row.submissionDateText)}</td>
            <td class="px-6 py-4"><div class="flex items-center gap-2"><span class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold ${escapeHtml(badge.className)}">${escapeHtml(badge.label)}</span>${cancelBtn}</div></td>
            <td class="px-6 py-4 text-gray-900 font-semibold">${escapeHtml(row.wishesCount)}/${MAX_DISPLAYED_WISHES}</td>
            <td class="px-6 py-4">${renderAssignmentCell(row)}</td>
            <td class="px-6 py-4"><div class="flex items-center justify-end gap-2">
                <button type="button" class="inline-flex items-center justify-center w-8 h-8 rounded-full border border-gray-300 text-gray-600 hover:bg-gray-100 transition" onclick="window.toggleWishDetails('${Number(studentRowKey)}')" aria-label="${tr('mobility_admin.show_the_wishes')}">
                    <svg class="w-4 h-4 transition ${isExpanded ? 'rotate-180' : ''}" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/></svg>
                </button>
            </div></td>
        </tr>
        ${isExpanded ? renderExpandedWishesRow(row) : ''}
    `;
}

export function renderDashboardTable() {
    const body = document.getElementById('wishesTableBody');
    const rows = filterDashboardRows(getDashboardRows(), readDashboardFilters(), universitiesById);
    const countText = tr(rows.length > 1 ? 'mobility_admin.results' : 'mobility_admin.result', { count: rows.length });
    document.getElementById('wishesResultsCount').innerText = countText;

    if (rows.length === 0) {
        body.innerHTML =
            `<tr><td colspan="8" class="px-6 py-12 text-center text-gray-500">${tr('mobility_admin.no_file_matches_the_filters')}</td></tr>`;
        return;
    }

    body.innerHTML = rows.map(renderStudentTableRow).join('');
}

export function toggleWishesModal() {
    const modal = document.getElementById('wishesModal');
    modal.classList.toggle('hidden');
}

callbacks.renderDashboardTable = renderDashboardTable;
