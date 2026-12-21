    // Security Logic for Critical Actions
    let currentActionCallback = null;
    let expectedCode = "";

    window.requireConfirmation = function (description, callback) {
        const modal = document.getElementById('confirmActionModal');
        const descEl = document.getElementById('confirmActionDescription');
        const codeDisplay = document.getElementById('confirmActionCodeDisplay');
        const codeInput = document.getElementById('confirmActionCodeInput');
        const btnConfirm = document.getElementById('confirmActionButton');

        // Generate random 6 character alphanumeric code
        expectedCode = Math.random().toString(36).substring(2, 8).toUpperCase();

        descEl.textContent = description;
        codeDisplay.textContent = expectedCode;
        codeInput.value = "";
        btnConfirm.disabled = true;
        btnConfirm.classList.add('opacity-50', 'cursor-not-allowed');

        currentActionCallback = callback;
        modal.classList.remove('hidden');

        setTimeout(() => codeInput.focus(), 100);
    };

    document.getElementById('confirmActionCodeInput').addEventListener('input', function (e) {
        const val = e.target.value.trim().toUpperCase();
        const btnConfirm = document.getElementById('confirmActionButton');
        if (val === expectedCode) {
            btnConfirm.disabled = false;
            btnConfirm.classList.remove('opacity-50', 'cursor-not-allowed');
        } else {
            btnConfirm.disabled = true;
            btnConfirm.classList.add('opacity-50', 'cursor-not-allowed');
        }
    });

    document.getElementById('confirmActionButton').addEventListener('click', function () {
        if (!document.getElementById('confirmActionButton').disabled && currentActionCallback) {
            document.getElementById('confirmActionModal').classList.add('hidden');
            currentActionCallback();
        }
    });

    window.forceSubmitWishesUI = function () {
        window.requireConfirmation(
            "Vous êtes sur le point de clôturer définitivement toutes les soumissions de vœux. Tous les étudiants ayant fait au moins 1 choix verront leur dossier verrouillé.",
            window.forceSubmitWishesExec
        );
    };

    window.runAssignmentUI = function () {
        window.requireConfirmation(
            "Vous êtes sur le point de lancer l'algorithme d'affectation automatique. Ceci écrase les affectations précédentes non validées.",
            window.runAssignmentExec
        );
    };

