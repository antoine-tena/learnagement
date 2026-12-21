    async function addUniversityToWishes(universityId, id_semestre) {
        const university = universitiesById.get(String(universityId));
        if (!university) {
            console.error('Universite introuvable pour id:', universityId);
            return;
        }

        if (wishedUniversities.has(`${university.id_partner_university}-${id_semestre}`)) {
            return;
        }

        try {
            /*const wishesEndpoint = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT)
                + "/university/etudiant/" + window.ENV.USER_ID
                + "/wish/" + university.id_partner_university;

            const response = await fetch(wishesEndpoint, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ id_semestre: id_semestre })
            });*/

            const wishesEndpoint = "/api.php?path=/university/etudiant/" + window.ENV.USER_ID + "/wish/" + university.id_partner_university;

            const response = await fetch(wishesEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ id_semestre: id_semestre })
            });

            if (!response.ok && response.status !== 409) {
                throw new Error(`Response status: ${response.status}`);
            }

            await refreshWishesFromServer();
            renderWishesList();
            updateMap();
            document.getElementById('wishesPanel').classList.remove('hidden');
        } catch (error) {
            console.error('Impossible d\'ajouter l\'université aux voeux :', error.message);
        }
    }

    async function deleteWish(idPartnerUniversity, idSemestre) {
        try {
            /*const deleteEndpoint = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT)
                + "/university/etudiant/" + window.ENV.USER_ID
                + "/wish/" + idPartnerUniversity
                + "/semestre/" + idSemestre;

            const response = await fetch(deleteEndpoint, {
                method: 'DELETE',
                headers: {
                    'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
                    'Content-Type': 'application/json'
                }
            });*/

            const deleteEndpoint = "/api.php?path=/university/etudiant/" + window.ENV.USER_ID
                + "/wish/" + idPartnerUniversity
                + "/semestre/" + idSemestre;
            const response = await fetch(deleteEndpoint, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            await refreshWishesFromServer();
            renderWishesList();
            updateMap();
        } catch (error) {
            console.error('Impossible de supprimer le voeu :', error.message);
        }
    }

    async function moveWish(idPartnerUniversity, idSemestre, direction) {
        try {
            /*const moveEndpoint = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT)
                + "/university/etudiant/" + window.ENV.USER_ID
                + "/wish/" + idPartnerUniversity
                + "/semestre/" + idSemestre
                + "/move/" + direction;

            const response = await fetch(moveEndpoint, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
                    'Content-Type': 'application/json'
                }
            });*/

            const moveEndpoint = "/api.php?path=/university/etudiant/" + window.ENV.USER_ID
                + "/wish/" + idPartnerUniversity
                + "/semestre/" + idSemestre
                + "/move/" + direction;
            const response = await fetch(moveEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            await refreshWishesFromServer();
            renderWishesList();
            updateMap();
        } catch (error) {
            console.error('Impossible de deplacer le voeu :', error.message);
        }
    }

    async function submitWishes() {
        if (!confirm("Êtes-vous sûr de vouloir soumettre vos voeux ? Cette action est définitive et vous ne pourrez plus les modifier par la suite.")) {
            return;
        }

        try {
            /*const submitEndpoint = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT)
                + "/university/etudiant/" + window.ENV.USER_ID
                + "/wishes/submit";

            const response = await fetch(submitEndpoint, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
                    'Content-Type': 'application/json'
                }
            });*/

            const submitEndpoint = "/api.php?path=/university/etudiant/" + window.ENV.USER_ID + "/wishes/submit";

            const response = await fetch(submitEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            alert('Voeux soumis avec succès !');
            await refreshWishesFromServer();
            renderWishesList();
            updateMap();
        } catch (error) {
            console.error('Impossible de soumettre les voeux :', error.message);
            alert('Erreur lors de la soumission des voeux.');
        }
    }
    
    window.addUniversityToWishes = addUniversityToWishes;
    window.deleteWish = deleteWish;
    window.moveWish = moveWish;
    window.submitWishes = submitWishes;

    window.submitDecision = async function(decision) {
        if (!confirm(`Êtes-vous sûr de vouloir ${decision === 'accepted' ? 'accepter' : 'refuser'} cette affectation ? Cette décision est définitive.`)) {
            return;
        }
        
        try {
            /*const endpoint = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT)
                + "/university/etudiant/" + window.ENV.USER_ID
                + "/assignment/decision";

            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${window.ENV.USER_TOKEN}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ decision })
            });*/

            const endpoint = "/api.php?path=/university/etudiant/" + window.ENV.USER_ID + "/assignment/decision";

            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ decision })
            });

            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || "Erreur inconnue");
            }

            // Mettre à jour l'état local
            assignment.status = decision;
            
            // Re-rendre la carte et ré-ouvrir la popup pour afficher le nouveau statut
            updateMap();
            setTimeout(() => {
                window.flyToUniversity(assignment.id_partner_university);
            }, 100);
            
        } catch (error) {
            console.error('Erreur lors de la décision :', error.message);
            alert("Une erreur est survenue : " + error.message);
        }
    }

