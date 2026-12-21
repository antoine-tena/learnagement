    function getLanguageFlags(languagesString) {
        if (!languagesString) return '';
        const flags = {
            'Allemand': '🇩🇪',
            'Anglais': '🇬🇧',
            'Espagnol': '🇪🇸',
            'Français': '🇫🇷',
            'Portugais': '🇵🇹',
            'Italien': '🇮🇹',
            'Japonais': '🇯🇵'
        };
        
        return languagesString.split(',').map(l => {
            const lang = l.trim();
            return flags[lang] ? `<span title="${escapeHtml(lang)}" class="text-base cursor-help">${flags[lang]}</span>` : escapeHtml(lang);
        }).join(' ');
    }

    function popupText(university) {
        const id_semestre = university.annee === 4 ? 8 : 9;
        const alreadyInWishes = wishedUniversities.has(`${university.id_partner_university}-${id_semestre}`);
        const uid = String(university.id_partner_university);
        // OLD CODE (Buggy: ne gère pas bien undefined ou les chaînes "null"):
        // const isSubmitted = Array.from(wishedUniversities.values()).some(w => w.submission_date !== null);
        const isSubmitted = Array.from(wishedUniversities.values()).some(w => Boolean(w.submission_date) && w.submission_date !== 'null' && w.submission_date !== 'None');

        window.MobilityMapState.popupState.set(uid, {
            photos: null,
            photoIndex: 0,
            streetView: null
        });
        
        return `
            <div class="popup-tabs">
                <button id="tab-photos-${uid}" type="button" class="popup-tab" onclick="window.switchPopupTab('${uid}', 'photos')">Photos</button>
                <button id="tab-street-${uid}" type="button" class="popup-tab" onclick="window.switchPopupTab('${uid}', 'streetview')">StreetView</button>
            </div>
            <div id="panel-photos-${uid}" class="popup-panel hidden">
                <div class="popup-carousel">
                    <div class="popup-photo-frame">
                        <img id="photo-image-${uid}" class="popup-photo" alt="Photo universite" />
                        <button id="photo-prev-${uid}" type="button" class="popup-carousel-btn left" onclick="window.prevPopupPhoto('${uid}')" disabled>‹</button>
                        <button id="photo-next-${uid}" type="button" class="popup-carousel-btn right" onclick="window.nextPopupPhoto('${uid}')" disabled>›</button>
                    </div>
                </div>
                <p id="photo-caption-${uid}" class="popup-photo-caption"></p>
                <p id="photo-status-${uid}" class="popup-status">Chargement des photos...</p>
            </div>
            <div id="panel-street-${uid}" class="popup-panel hidden">
                <div id="streetview-${uid}" class="popup-streetview"></div>
                <p id="street-status-${uid}" class="popup-status">Chargement du Street View...</p>
                <div class="popup-streetview-actions">
                    <button id="street-open-${uid}" type="button" class="popup-streetview-expand" onclick="window.openStreetViewModal('${uid}')" disabled>Ouvrir en grand</button>
                </div>
            </div>
            <b>${escapeHtml(university.name)}</b> (${escapeHtml(university.code)})<br/>
            <em class="text-[0.75rem]">${escapeHtml(university.address)}, ${escapeHtml(university.country)}</em><br/>
            ${getLanguageFlags(university.languages)}<br/>
            S${university.annee == 4 ? '8' : '9'} : 
            ${escapeHtml(university.number_of_places)} place${university.number_of_places > 1 ? 's' : ''}<br/>
            ${university.note_min !== null ? `Note min : ${university.note_min}<br/>` : ''}
            <a href="${escapeHtml(university.website)}" target="_blank">${escapeHtml(university.website)}</a><br/>
            ${
                (assignment && String(assignment.id_partner_university) === uid) ? 
                    (assignment.status === 'pending' ? `
                        <div class="mt-3 flex gap-2">
                            <button onclick="window.submitDecision('declined')" class="flex-1 px-2 py-1.5 bg-red-100 hover:bg-red-200 text-red-700 text-xs font-semibold rounded border border-red-200 transition">Refuser</button>
                            <button onclick="window.submitDecision('accepted')" class="flex-1 px-2 py-1.5 bg-green-600 hover:bg-green-700 text-white text-xs font-semibold rounded shadow-sm transition">Accepter</button>
                        </div>
                    ` : assignment.status === 'accepted' ? `
                        <div class="mt-3 text-xs font-semibold p-2 rounded text-center bg-green-50 text-green-700 border border-green-200">Affectation acceptée</div>
                    ` : `
                        <div class="mt-3 text-xs font-semibold p-2 rounded text-center bg-red-50 text-red-700 border border-red-200">Affectation refusée</div>
                    `)
                : window.MobilityMapState.campaignOpen === false ? `
                    <div class="mt-2 inline-flex items-center gap-1.5 rounded bg-gray-100 border border-gray-200 px-3 py-1.5 text-xs font-semibold text-gray-500 cursor-not-allowed">
                        <span>⏳</span> Disponible après le lancement de la campagne
                    </div>
                ` : `
                    <button
                        type="button"
                        onclick="window.addUniversityToWishes('${uid}', ${university.annee === 4 ? 8 : 9})"
                        ${alreadyInWishes || wishedUniversities.size >= 5 || isSubmitted ? 'disabled' : ''}
                        class="mt-2 inline-flex items-center rounded bg-primary px-3 py-1.5 text-sm font-semibold text-white hover:opacity-90 cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                    >
                        ${alreadyInWishes ? 'Déjà dans les voeux' : isSubmitted ? 'Voeux déjà soumis' : wishedUniversities.size < 5 ? 'Ajouter aux voeux' : 'Maximum de voeux atteint'}
                    </button>
                `
            }
        `;
    }

