import { getDashboardRows } from './wishes_table.js';

const RECENT_SUBMISSION_DAYS = 7;
const MILLISECONDS_PER_DAY = 86_400_000;

export function isRecentSubmission(submissionDate, referenceDate = new Date()) {
    if (!(submissionDate instanceof Date) || Number.isNaN(submissionDate.getTime())) {
        return false;
    }
    const elapsedMs = referenceDate.getTime() - submissionDate.getTime();
    return elapsedMs >= 0 && elapsedMs <= RECENT_SUBMISSION_DAYS * MILLISECONDS_PER_DAY;
}

export function computeKpis(rows, referenceDate = new Date()) {
    const submittedCount = rows.filter((row) => row.isSubmitted).length;
    const incompleteCount = rows.length - submittedCount;
    const recentCount = rows.filter(
        (row) => row.isSubmitted && isRecentSubmission(row.submissionDate, referenceDate),
    ).length;
    const targetedUniversityIds = new Set(
        rows.flatMap((row) => row.wishes.map((wish) => String(wish.id_partner_university || ''))).filter(Boolean),
    );

    return {
        submittedCount,
        incompleteCount,
        targetedUniversitiesCount: targetedUniversityIds.size,
        recentCount,
    };
}

export function refreshKpis(referenceDate = new Date()) {
    const metrics = computeKpis(getDashboardRows(), referenceDate);
    document.getElementById('kpiStudents').innerText = String(metrics.submittedCount);
    document.getElementById('kpiIncomplete').innerText = String(metrics.incompleteCount);
    document.getElementById('kpiUniversities').innerText = String(metrics.targetedUniversitiesCount);
    document.getElementById('kpiRecent').innerText = String(metrics.recentCount);
    return metrics;
}
