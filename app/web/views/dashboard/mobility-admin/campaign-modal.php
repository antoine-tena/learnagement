    <div id="campaignModal" class="hidden fixed inset-0 bg-gray-900 bg-opacity-50 z-[2000] flex items-center justify-center p-4">
        <div class="bg-white rounded-xl shadow-xl w-full max-w-7xl p-6 max-h-[90vh] overflow-y-auto">
            <div class="flex justify-between items-start mb-6">
                <h3 class="text-xl font-bold text-gray-900 flex items-center gap-2">
                    Lancement de la campagne & Redoublants
                </h3>
                <button onclick="document.getElementById('campaignModal').classList.add('hidden')" class="text-gray-400 hover:text-gray-600">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                </button>
            </div>
            
            <div class="mb-4">
                <p class="text-sm font-bold text-gray-800 mb-3">Saisissez l'ID des étudiants doublants et leur Moyenne Centrée Réduite manuellement avant de lancer la campagne.</p>
                <div class="flex gap-2 mb-3">
                    <input type="number" id="doublantEtudiantId" placeholder="ID Étudiant" class="w-1/2 text-sm border-gray-300 rounded-lg shadow-sm focus:ring-blue-500 focus:border-blue-500">
                    <input type="number" step="0.01" id="doublantZScore" placeholder="Moyenne C. Réduite" class="w-1/2 text-sm border-gray-300 rounded-lg shadow-sm focus:ring-blue-500 focus:border-blue-500">
                </div>
                <button type="button" onclick="window.addDoublantToList()" class="mb-3 w-full inline-flex justify-center items-center gap-2 px-4 py-2 text-sm font-semibold text-blue-700 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 transition">Ajouter à la liste</button>
                
                <div class="flex justify-between items-center mb-2 mt-4 hidden" id="doublantsHeader">
                    <h5 class="text-sm font-bold text-gray-700">Liste des doublants ajoutés</h5>
                    <div class="flex items-center gap-2">
                        <div id="doublantsFiliereCounters" class="flex flex-wrap gap-2 justify-end"></div>
                        <span class="bg-gray-100 text-gray-800 text-xs font-bold px-2.5 py-1 rounded shadow-sm border border-gray-200" id="doublantsCount">0 total</span>
                    </div>
                </div>
                <ul id="doublantsList" class="text-sm text-gray-600 mb-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 max-h-[32rem] overflow-y-auto p-1"></ul>

                <hr class="border-gray-200 mb-6">
                
                <div id="campaignLaunchControls">
                    <button id="btnLaunchCampaign" onclick="window.launchCampaign()" class="w-full inline-flex justify-center items-center gap-2 px-4 py-3 text-sm font-semibold text-white bg-green-600 rounded-lg shadow hover:bg-green-700 transition">
                        <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"></path><path stroke-linecap="round" stroke-linejoin="round" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                        Ouvrir la campagne & Calculer les scores
                    </button>
                </div>
                
                <div id="campaignProgressContainer" class="hidden w-full mt-4 p-4 bg-white border border-gray-200 rounded-lg shadow-sm">
                    <div class="flex justify-between text-xs font-semibold text-gray-700 mb-2">
                        <span id="campaignProgressText">Lancement en cours...</span>
                        <span id="campaignProgressPercent">0%</span>
                    </div>
                    <div class="w-full bg-gray-200 rounded-full h-2.5">
                        <div id="campaignProgressBar" class="bg-green-600 h-2.5 rounded-full transition-all duration-300" style="width: 0%"></div>
                    </div>
                </div>
            </div>
        </div>
    </div>

