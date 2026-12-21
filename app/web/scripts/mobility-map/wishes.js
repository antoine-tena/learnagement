import { escapeHtml, fetchWishes } from './api.js';

export const wishedUniversities = new Map();

export async function refreshWishesFromServer() {
    const wishes = await fetchWishes();
    wishedUniversities.clear();
    wishes.forEach((wish) => {
        wishedUniversities.set(`${Number(wish.id_partner_university)}-${Number(wish.id_semestre)}`, wish);
    });
}

function closedNoticeHtml() {
    return `
        <li class="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800" role="status">
            <strong class="block">${tr('mobility_map.wishes_entry_closed')}</strong>
            ${tr('mobility_map.wishes_can_no_longer_change')}
        </li>
    `;
}

// La saisie a été close pendant que la page restait ouverte : l'API répond 409.
async function handleClosedPhase(response) {
    if (response.status !== 409) return false;
    window.MobilityMapState.wishesClosed = true;
    document.getElementById('campaignOpenBadge')?.classList.add('hidden');
    alert(tr('mobility_map.wishes_closed_while_you_were_editing'));
    await refreshWishesFromServer();
    renderWishesList();
    window.updateMap();
    return true;
}

export function renderWishesList() {
    const wishesList = document.getElementById('wishesList');
    const wishesEmpty = document.getElementById('wishesEmpty');
    const wishesCount = document.getElementById('wishesCount');
    const wishes = Array.from(wishedUniversities.values())
        .sort((a, b) => (a.priority ?? 999) - (b.priority ?? 999));

    wishesCount.innerText = String(wishes.length) + '/5';
    const isClosed = window.MobilityMapState.wishesClosed === true;

    if (wishes.length === 0) {
        wishesList.innerHTML = isClosed ? closedNoticeHtml() : '';
        if (isClosed) {
            wishesEmpty.classList.add('hidden');
        } else if (window.MobilityMapState.campaignOpen !== false) {
            wishesEmpty.classList.remove('hidden');
        }
        return;
    }

    wishesEmpty.classList.add('hidden');

    const isSubmitted = wishes.some((w) => Boolean(w.submission_date) && w.submission_date !== 'null' && w.submission_date !== 'None');

    const campaignOpenBadge = document.getElementById('campaignOpenBadge');
    const wishesSubmittedBadge = document.getElementById('wishesSubmittedBadge');

    if (window.MobilityMapState.campaignOpen !== false) {
        if (isSubmitted) {
            if (campaignOpenBadge) campaignOpenBadge.classList.add('hidden');
            if (wishesSubmittedBadge) wishesSubmittedBadge.classList.remove('hidden');
        } else {
            if (campaignOpenBadge && !isClosed) campaignOpenBadge.classList.remove('hidden');
            if (wishesSubmittedBadge) wishesSubmittedBadge.classList.add('hidden');
        }
    }

    wishesList.innerHTML = (isClosed ? closedNoticeHtml() : '') + wishes
        .map((wish, index) => `
        <li class="rounded border border-gray-200 bg-gray-50 p-2">
            <div class="flex items-center gap-4 mb-1">
                <span class="font-semibold text-lg text-gray-800">${Number(index) + 1}</span>
                <div class="flex items-center justify-between gap-2 w-full">
                    <div class="cursor-pointer flex-1 hover:text-primary transition-colors" onclick="window.flyToUniversity('${Number(wish.id_partner_university)}')" title="${tr('mobility_map.view_on_the_map')}">
                        <p class="text-sm text-gray-800"><strong class="font-semibold">[S${escapeHtml(wish.id_semestre)}] ${escapeHtml(wish.name)}</strong> (${escapeHtml(wish.code)})</p>
                        <p class="text-xs text-gray-600">${escapeHtml(wish.country)}</p>
                    </div>
                    <div class="flex items-center gap-1 ${isSubmitted || isClosed ? 'hidden' : ''}">
                        <button
                            type="button"
                            onclick="window.moveWish(${Number(wish.id_partner_university)}, ${Number(wish.id_semestre)}, 'up')"
                            ${(index === 0) ? 'disabled' : ''}
                            class="p-1 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-700 disabled:opacity-30 disabled:hover:bg-transparent transition"
                            title="${tr('mobility_map.move_the_wish_up')}"
                        >
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 10l7-7m0 0l7 7m-7-7v18"></path></svg>
                        </button>
                        <button
                            type="button"
                            onclick="window.moveWish(${Number(wish.id_partner_university)}, ${Number(wish.id_semestre)}, 'down')"
                            ${(index === wishes.length - 1) ? 'disabled' : ''}
                            class="p-1 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-700 disabled:opacity-30 disabled:hover:bg-transparent transition"
                            title="${tr('mobility_map.move_the_wish_down')}"
                        >
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3"></path></svg>
                        </button>
                        <button
                            type="button"
                            onclick="window.deleteWish(${Number(wish.id_partner_university)}, ${Number(wish.id_semestre)})"
                            class="p-1 rounded hover:bg-red-50 text-gray-400 hover:text-red-500 transition ml-1"
                            title="${tr('mobility_map.delete_the_wish')}"
                        >
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                        </button>
                    </div>
                </div>
            </div>
        </li>
        `)
        .join('');

    if (isClosed) return;

    wishesList.innerHTML += `
        <button
            type="button"
            onclick="window.submitWishes()"
            class="mt-3 w-full rounded bg-primary px-3 py-2 text-sm font-semibold text-white cursor-pointer disabled:cursor-not-allowed disabled:bg-gray-400"
            ${wishes.length < 1 || isSubmitted ? 'disabled' : ''}
        >
            ${isSubmitted ? tr('mobility_map.wishes_submitted') : tr('mobility_map.submit_my_wishes')}
        </button>
    `;
}

export async function addUniversityToWishes(universityId, idSemestre) {
    const university = window.MobilityMapState.universitiesById.get(String(universityId));
    if (!university) {
        console.error('Universite introuvable pour id:', universityId);
        return;
    }

    if (wishedUniversities.has(`${university.id_partner_university}-${idSemestre}`)) {
        return;
    }

    try {
        const wishesEndpoint = '/api.php?path=/university/etudiant/' + window.ENV.USER_ID + '/wish/' + university.id_partner_university;

        const response = await fetch(wishesEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ id_semestre: idSemestre }),
        });

        if (await handleClosedPhase(response)) {
            document.getElementById('wishesPanel').classList.remove('hidden');
            return;
        }
        if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        await refreshWishesFromServer();
        renderWishesList();
        window.updateMap();
        document.getElementById('wishesPanel').classList.remove('hidden');
    } catch (error) {
        console.error("Impossible d'ajouter l'université aux voeux :", error.message);
    }
}

export async function deleteWish(idPartnerUniversity, idSemestre) {
    try {
        const deleteEndpoint = '/api.php?path=/university/etudiant/' + window.ENV.USER_ID
            + '/wish/' + idPartnerUniversity
            + '/semestre/' + idSemestre;
        const response = await fetch(deleteEndpoint, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (await handleClosedPhase(response)) return;
        if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        await refreshWishesFromServer();
        renderWishesList();
        window.updateMap();
    } catch (error) {
        console.error('Impossible de supprimer le voeu :', error.message);
    }
}

export async function moveWish(idPartnerUniversity, idSemestre, direction) {
    try {
        const moveEndpoint = '/api.php?path=/university/etudiant/' + window.ENV.USER_ID
            + '/wish/' + idPartnerUniversity
            + '/semestre/' + idSemestre
            + '/move/' + direction;
        const response = await fetch(moveEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (await handleClosedPhase(response)) return;
        if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        await refreshWishesFromServer();
        renderWishesList();
        window.updateMap();
    } catch (error) {
        console.error('Impossible de deplacer le voeu :', error.message);
    }
}

export async function submitWishes() {
    if (!confirm(tr('mobility_map.are_you_sure_you_want'))) {
        return;
    }

    try {
        const submitEndpoint = '/api.php?path=/university/etudiant/' + window.ENV.USER_ID + '/wishes/submit';

        const response = await fetch(submitEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (await handleClosedPhase(response)) return;
        if (!response.ok) {
            throw new Error(`Response status: ${response.status}`);
        }

        alert(tr('mobility_map.wishes_submitted_successfully'));
        await refreshWishesFromServer();
        renderWishesList();
        window.updateMap();
    } catch (error) {
        console.error('Impossible de soumettre les voeux :', error.message);
        alert(tr('mobility_map.error_while_submitting_your_wishes'));
    }
}

export async function submitDecision(decision) {
    if (!confirm(tr(decision === 'accepted' ? 'mobility_map.confirm_accept' : 'mobility_map.confirm_decline'))) {
        return;
    }

    try {
        const endpoint = '/api.php?path=/university/etudiant/' + window.ENV.USER_ID + '/assignment/decision';

        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ decision }),
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || tr('mobility_map.unknown_error'));
        }

        window.MobilityMapState.assignment.status = decision;

        window.updateMap();
        setTimeout(() => {
            window.flyToUniversity(window.MobilityMapState.assignment.id_partner_university);
        }, 100);
    } catch (error) {
        console.error('Erreur lors de la décision :', error.message);
        alert(tr('mobility_map.error_detail', { detail: error.message }));
    }
}
