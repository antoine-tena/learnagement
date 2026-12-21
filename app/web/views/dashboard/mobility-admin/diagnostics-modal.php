    <div id="diagnosticsModal"
        class="hidden fixed inset-0 bg-gray-900 bg-opacity-50 z-[2000] flex items-center justify-center p-4">
        <div class="bg-white rounded-xl shadow-xl w-full max-w-5xl p-6 max-h-[95vh] overflow-y-auto">
            <div class="flex items-center justify-between mb-6">
                <h3 class="text-xl font-bold text-gray-900 flex items-center gap-2">
                    <svg class="w-6 h-6 text-indigo-600" fill="none" stroke="currentColor" stroke-width="2"
                        viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round"
                            d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z" />
                        <path stroke-linecap="round" stroke-linejoin="round"
                            d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z" />
                    </svg>
                    Diagnostique & Statistiques (Telling Story)
                </h3>
                <button onclick="document.getElementById('diagnosticsModal').classList.add('hidden')"
                    class="text-gray-400 hover:text-gray-600 transition">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                </button>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <!-- Graphe 1 -->
                <div class="bg-gray-50 border rounded-xl p-4 shadow-sm flex flex-col items-center">
                    <h4 class="font-bold text-gray-700 mb-2 text-center text-sm">1. Statut Global de la Mobilité</h4>
                    <p class="text-xs text-gray-500 mb-4 text-center">La population totale de la promotion étudiée.</p>
                    <div class="w-full relative h-48 flex justify-center">
                        <canvas id="chartGlobalStatus"></canvas>
                    </div>
                    <div class="mt-4 flex gap-4 text-xs font-semibold text-indigo-600">
                        <a href="#" onclick="exportDiagnosticData('validated')"
                            class="hover:underline flex items-center gap-1"><svg class="w-3 h-3" fill="none"
                                stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-3 3m0 0l-3-3m3 3V4" />
                            </svg> Validés</a>
                        <a href="#" onclick="exportDiagnosticData('remaining')"
                            class="hover:underline flex items-center gap-1"><svg class="w-3 h-3" fill="none"
                                stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-3 3m0 0l-3-3m3 3V4" />
                            </svg> Non validés</a>
                    </div>
                </div>

                <!-- Graphe 2 -->
                <div class="bg-gray-50 border rounded-xl p-4 shadow-sm flex flex-col items-center">
                    <h4 class="font-bold text-gray-700 mb-2 text-center text-sm">2. Avancement des étudiants à traiter
                    </h4>
                    <p class="text-xs text-gray-500 mb-4 text-center">Ceux qui n'ont pas encore validé leur mobilité.
                    </p>
                    <div class="w-full relative h-48 flex justify-center">
                        <canvas id="chartWishesStatus"></canvas>
                    </div>
                    <div class="mt-4 flex gap-3 text-[11px] font-semibold text-indigo-600 flex-wrap justify-center">
                        <a href="#" onclick="exportDiagnosticData('submitted')"
                            class="hover:underline flex items-center gap-1"><svg class="w-3 h-3" fill="none"
                                stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-3 3m0 0l-3-3m3 3V4" />
                            </svg> Soumis</a>
                        <a href="#" onclick="exportDiagnosticData('in_progress')"
                            class="hover:underline flex items-center gap-1"><svg class="w-3 h-3" fill="none"
                                stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-3 3m0 0l-3-3m3 3V4" />
                            </svg> En cours</a>
                        <a href="#" onclick="exportDiagnosticData('retardataires')"
                            class="hover:underline flex items-center gap-1"><svg class="w-3 h-3" fill="none"
                                stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-3 3m0 0l-3-3m3 3V4" />
                            </svg> Retardataires</a>
                    </div>
                </div>

                <!-- Graphe 3 -->
                <div class="bg-gray-50 border rounded-xl p-4 shadow-sm flex flex-col items-center">
                    <h4 class="font-bold text-gray-700 mb-2 text-center text-sm">3. Nombre de choix effectués</h4>
                    <p class="text-xs text-gray-500 mb-4 text-center">Répartition du nombre de vœux enregistrés.</p>
                    <div class="w-full relative h-48 flex justify-center">
                        <canvas id="chartWishesDistribution"></canvas>
                    </div>
                </div>
            </div>

            <div class="mt-8 flex justify-end">
                <button onclick="document.getElementById('diagnosticsModal').classList.add('hidden')"
                    class="px-5 py-2 text-sm font-semibold text-gray-700 bg-gray-200 hover:bg-gray-300 rounded-lg transition">Fermer</button>
            </div>
        </div>
    </div>
