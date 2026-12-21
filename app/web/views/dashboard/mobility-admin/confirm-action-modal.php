    <!-- Confirmation Code Modal -->
    <div id="confirmActionModal"
        class="hidden fixed inset-0 bg-gray-900 bg-opacity-75 z-[3000] flex items-center justify-center p-4">
        <div class="bg-white rounded-xl shadow-xl w-full max-w-sm p-6 text-center">
            <h3 class="text-lg font-bold text-red-600 mb-2">Action Critique</h3>
            <p class="text-sm text-gray-600 mb-4" id="confirmActionDescription"></p>

            <div class="bg-gray-100 p-3 rounded mb-4 font-mono text-xl tracking-[0.2em] font-bold text-gray-800 select-none"
                id="confirmActionCodeDisplay"></div>

            <p class="text-xs text-gray-500 mb-2">Veuillez recopier le code ci-dessus pour confirmer :</p>
            <input type="text" id="confirmActionCodeInput"
                class="w-full text-center text-lg font-mono border-gray-300 rounded focus:ring-red-500 focus:border-red-500 mb-4 uppercase"
                placeholder="Entrez le code" autocomplete="off">

            <div class="flex gap-3 justify-center">
                <button onclick="document.getElementById('confirmActionModal').classList.add('hidden')"
                    class="px-4 py-2 text-sm font-semibold text-gray-600 bg-gray-200 hover:bg-gray-300 rounded transition">Annuler</button>
                <button id="confirmActionButton"
                    class="px-4 py-2 text-sm font-semibold text-white bg-red-600 hover:bg-red-700 rounded transition opacity-50 cursor-not-allowed"
                    disabled>Confirmer</button>
            </div>
        </div>
    </div>
