    <!-- Map component -->
    <div id="map" class="absolute inset-0" style="height: 100%; width: 100%;"></div>

    <!-- Street View Modal (grand format) -->
    <div id="streetViewModal" class="streetview-modal">
        <div class="streetview-content">
            <div class="streetview-header">
                <h2 id="streetViewTitle" class="text-lg font-semibold"></h2>
                <button class="streetview-close" onclick="window.closeStreetViewModal()">x</button>
            </div>
            <div id="streetViewPanoramaModal" style="width: 100%; height: 100%;"></div>
        </div>
    </div>

    <!-- Quota Display (Bottom Left) -->
    <div id="studentQuotaContainer" class="hidden absolute bottom-6 left-4 z-[1000] bg-white/95 border border-indigo-100 rounded-lg shadow-lg p-4 backdrop-blur-sm pointer-events-none">
        <p class="text-[10px] uppercase font-bold text-indigo-700 tracking-wide mb-1">Quota - <span id="quotaFiliereName">...</span></p>
        <div class="flex gap-4">
            <div class="flex items-center gap-1">
                <span class="text-xs font-semibold text-indigo-600">S8:</span>
                <span class="text-sm font-bold text-indigo-900" id="quotaS8Count">-</span>
            </div>
            <div class="flex items-center gap-1">
                <span class="text-xs font-semibold text-indigo-600">S9:</span>
                <span class="text-sm font-bold text-indigo-900" id="quotaS9Count">-</span>
            </div>
        </div>
    </div>

