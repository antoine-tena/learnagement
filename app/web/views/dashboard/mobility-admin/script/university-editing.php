    window.toggleUniversityPlacesEditor = function (rowKey) {
        const key = String(rowKey);
        if (expandedUniversityRows.has(key)) {
            expandedUniversityRows.delete(key);
        } else {
            expandedUniversityRows.add(key);
        }
        renderUniversitiesAdminTable();
    };

    window.updateUniversityMeta = function (rowKey, field, value) {
        const university = getEditableUniversityByKey(rowKey);
        if (!university) return;
        university[field] = value;
    };

    window.updateUniversityPlace = function (rowKey, placeIndex, value) {
        const university = getEditableUniversityByKey(rowKey);
        if (!university || !university.filieres[placeIndex]) return;
        const parsed = Number.parseInt(value, 10);
        university.filieres[placeIndex].number_of_places = Number.isNaN(parsed) ? 0 : Math.max(0, parsed);
        const firstPlace = university.filieres[0];
        if (firstPlace) {
            university.number_of_places = firstPlace.number_of_places;
            university.annee = firstPlace.annee;
        }
        updateMap();
    };

    window.removeUniversityPlace = function (rowKey, placeIndex) {
        const university = getEditableUniversityByKey(rowKey);
        if (!university) return;
        university.filieres.splice(placeIndex, 1);
        university.filiereIds = new Set(university.filieres.map((f) => String(f.id_filiere)));
        renderUniversitiesAdminTable();
        updateMap();
    };

    window.addUniversityPlace = function (rowKey, annee) {
        const university = getEditableUniversityByKey(rowKey);
        if (!university) return;
        const filiereSelectEl = document.getElementById(`addPlaceFiliereS${annee === 4 ? '8' : '9'}-${rowKey}`);
        if (!filiereSelectEl) return;

        const filiereId = String(filiereSelectEl.value);

        const alreadyExists = university.filieres.some(f => String(f.id_filiere) === filiereId && Number(f.annee) === Number(annee));
        if (alreadyExists) {
            window.alert(`Cette filière a déjà été ajoutée pour le semestre S${annee === 4 ? '8' : '9'}.`);
            return;
        }

        const filiereMeta = filieresById.get(filiereId);

        university.filieres.push({
            id_filiere: Number.parseInt(filiereId, 10),
            nom_filiere: filiereMeta?.nom_filiere || 'Filiere',
            nom_long: filiereMeta?.nom_long || '',
            annee,
            number_of_places: 1,
        });
        university.filiereIds.add(filiereId);
        const firstPlace = university.filieres[0];
        if (firstPlace) {
            university.number_of_places = firstPlace.number_of_places;
            university.annee = firstPlace.annee;
        }

        renderUniversitiesAdminTable();
        updateMap();
    };

    window.saveUniversityDraft = async function (rowKey) {
        const university = getEditableUniversityByKey(rowKey);
        if (!university) return;

        const payload = {
            name: String(university.name || '').trim(),
            country: String(university.country || '').trim(),
            code: university.code || null,
            address: university.address || null,
            latitude: Number(university.latitude || 0),
            longitude: Number(university.longitude || 0),
            website: university.website || null,
            languages: university.languages || null,
            note_min: university.note_min === null || university.note_min === undefined || university.note_min === ''
                ? null
                : Number(university.note_min),
            type: university.type || 'ERASMUS',
            S8_total_places: Number(university.S8_total_places || 0),
            S9_total_places: Number(university.S9_total_places || 0),
            places: (university.filieres || []).map((f) => ({
                id_filiere: Number(f.id_filiere),
                annee: Number(f.annee),
                number_of_places: Math.max(0, Number.parseInt(f.number_of_places ?? 0, 10) || 0),
            })),
        };

        if (!payload.name || !payload.country) {
            window.alert('Nom et pays sont obligatoires.');
            return;
        }

        // const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + `/university/admin/${university.id_partner_university}`;
        // const method = 'PUT';
        //
        // const response = await fetch(url, {
        //     method,
        //     headers: {
        //         'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
        //         'Content-Type': 'application/json',
        //     },
        //     body: JSON.stringify(payload),
        // });
        //
        // if (!response.ok) {
        //     const detail = await parseApiError(response);
        //     window.alert(`Enregistrement impossible: ${detail}`);
        //     return;
        // }

        //ToDo Check
        const endpoint =`/api.php?path=/university/admin/${university.id_partner_university}`
        const response = await fetch(endpoint, {
            method: 'PUT',
            body: JSON.stringify(payload),
        });
        if (!response.ok) {
            const detail = await parseApiError(response);
            throw new Error(`Response status: ${response.status} - ${detail}`);
        }



        await refreshAllData();
        window.alert('Université mise à jour avec succès !');
    };

