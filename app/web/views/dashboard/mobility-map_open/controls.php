    <!-- Contrôles et panneaux superposés -->
    <div class="absolute top-[10px] left-[55px] z-[1000] flex max-w-[92vw] flex-col items-start gap-2.5">
        <div id="mapControls" class="flex items-center gap-2">
            <button onclick="document.getElementById('filterForm').classList.toggle('hidden')"
                class="bg-white hover:bg-gray-100 text-gray-800 font-semibold py-2 px-4 border border-gray-400 rounded shadow text-sm">
                Filtres
            </button>
<!--            <button id="wishesBtn" onclick="document.getElementById('wishesPanel').classList.toggle('hidden')"-->
<!--                class="bg-white hover:bg-gray-100 text-gray-800 font-semibold py-2 px-4 border border-gray-400 rounded shadow text-sm">-->
<!--                Voeux-->
<!--            </button>-->
            <div id="campaignOpenBadge" class="hidden bg-blue-50 text-blue-800 font-semibold py-2 px-4 border border-blue-200 rounded shadow text-sm flex items-center gap-2 pointer-events-none">
                <span class="text-blue-500">ℹ️</span> Campagne en cours
            </div>
            <div id="wishesSubmittedBadge" class="hidden bg-green-50 text-green-800 font-semibold py-2 px-4 border border-green-200 rounded shadow text-sm flex items-center gap-2 pointer-events-none">
                <span class="text-green-500">✅</span> Vœux soumis
            </div>
        </div>

        <form id="filterForm" onsubmit="return false;" class="hidden bg-white p-4 rounded-lg shadow-lg border border-gray-200">
            <div class="flex flex-wrap justify-center items-center gap-4">
                <div class="flex flex-col">
                    <label for="semestreSelect" class="text-xs font-semibold text-gray-600 mb-1">Semestre</label>
                    <select name="semestre" id="semestreSelect" onchange="updateMap()" class="border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:border-primary min-w-24">
                    <option>Tous</option>
                    <option value="S8">S8</option>
                    <option value="S9">S9</option>
                    </select>
                </div>
                <div class="flex flex-col">
                    <label for="filiereSelect" class="text-xs font-semibold text-gray-600 mb-1">Filière</label>
                    <select name="filiere" id="filiereSelect" onchange="updateMap()" class="border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:border-primary min-w-24">
                        <option>Toutes</option>
                        <option value="BAT">BAT</option>
                        <option value="EIT">EIT</option>
                        <option value="IDU">IDU</option>
                        <option value="MM">MM</option>
                        <option value="SEA">SEA</option>
                    </select>
                </div>
                <div class="flex flex-col">
                    <div class="flex justify-between items-center mb-1">
                        <label for="noteMinRange" class="text-xs font-semibold text-gray-600">Note minimale</label>
                        <span id="noteMinValue" class="text-xs font-bold text-gray-700">20</span>
                    </div>
                    <input type="range" name="notemin" id="noteMinRange" min="0" max="20" value="20" class="w-32 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-primary" oninput="document.getElementById('noteMinValue').innerText = this.value; updateMap()">
                </div>
            </div>
        </form>

        <aside id="wishesPanel" class="hidden w-[min(92vw,22rem)] max-h-[80vh] overflow-y-auto bg-white/95 p-4 rounded-lg shadow-lg border border-gray-200 backdrop-blur-sm">
            <div class="mb-3 flex items-center justify-between">
                <h2 class="text-sm font-semibold text-gray-800">Mes voeux</h2>
                <span id="wishesCount" class="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-semibold text-primary">0/5</span>
            </div>
            <div id="campaignClosedNotice" class="hidden mb-3 bg-amber-50 border border-amber-200 rounded-lg p-3">
                <p class="text-xs font-bold text-amber-800">Inscriptions non disponibles.</p>
                <p class="text-xs text-amber-700 mt-0.5">La campagne n'est pas encore lancée. Revenez après l'annonce
                    officielle pour soumettre vos vœux.</p>
            </div>
            <p id="wishesEmpty" class="text-sm text-gray-500">Aucun voeu pour le moment.</p>
            <ul id="wishesList" class="space-y-2"></ul>
        </aside>
    </div>
