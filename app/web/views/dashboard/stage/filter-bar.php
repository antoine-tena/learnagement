        <!-- Barre d'outils -->
        <div class="bg-white border border-black/8 rounded-xl mb-5">
            <form method="GET">
                <input type="hidden" name="filtre" value="<?= $t->e($filtre) ?>">
                <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 p-3">

                    <!-- Recherche -->
                    <div class="relative flex-1 border border-black/8 rounded-lg py-2">
                        <?= $t->component("search_bar", props: [
                            "size" => "lg",
                            "value"=> $t->e($recherche),
                            "placeholder" => "Rechercher un étudiant, entreprise..."
                        ]) ?>
                    </div>

                    <!-- Filtre enseignant -->
                    <div class="relative">
                        <div class="absolute inset-y-0 left-3 flex items-center pointer-events-none">
                            <svg width="14" height="14" fill="none" viewBox="0 0 24 24">
                                <circle cx="12" cy="8" r="4" stroke="#94a3b8" stroke-width="1.8"/>
                                <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" stroke="#94a3b8" stroke-width="1.8" stroke-linecap="round"/>
                            </svg>
                        </div>
                        <select name="id_enseignant"
                                class="text-sm text-[#0f2744] bg-slate-50 border border-black/8 rounded-lg pl-9 pr-8 py-2 outline-none focus:border-blue-500 focus:bg-white transition-colors appearance-none cursor-pointer min-w-44">
                            <option value="">Tous les enseignants</option>
                            <?php foreach ($enseignants as $ens): ?>
                                <option value="<?= $ens['id_enseignant'] ?>"
                                    <?= ($filtre_enseignant ?? '') == $ens['id_enseignant'] ? 'selected' : '' ?>>
                                    <?= htmlspecialchars($ens['nom'] . ' ' . $ens['prenom']) ?>
                                </option>
                            <?php endforeach; ?>
                        </select>
                        <div class="absolute inset-y-0 right-2.5 flex items-center pointer-events-none">
                            <svg width="12" height="12" fill="none" viewBox="0 0 24 24">
                                <polyline points="6 9 12 15 18 9" stroke="#94a3b8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                            </svg>
                        </div>
                    </div>

                    <!-- Séparateur vertical -->
                    <div class="hidden sm:block w-px h-8 bg-black/8 shrink-0"></div>

                    <!-- Bouton soumettre -->
                    <button type="submit"
                            class="inline-flex items-center justify-center gap-2 px-4 py-2 bg-[#0f2744] hover:bg-[#1a3a5c] text-white text-sm font-medium rounded-lg transition-colors shrink-0">
                        <svg width="13" height="13" fill="none" viewBox="0 0 24 24">
                            <circle cx="11" cy="11" r="8" stroke="currentColor" stroke-width="2"/>
                            <line x1="21" y1="21" x2="16.65" y2="16.65" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                        </svg>
                        Filtrer
                    </button>

                    <!-- Réinitialiser -->
                    <?php if ($filtre !== 'tous' || !empty($recherche) || !empty($filtre_enseignant)): ?>
                        <a href="?filtre=tous"
                        class="inline-flex items-center justify-center gap-1.5 px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-600 text-sm font-medium rounded-lg transition-colors shrink-0">
                            <svg width="13" height="13" fill="none" viewBox="0 0 24 24">
                                <line x1="18" y1="6" x2="6" y2="18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                                <line x1="6" y1="6" x2="18" y2="18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                            </svg>
                            Réinitialiser
                        </a>
                    <?php endif; ?>

                </div>

                <!-- Bande inférieure : résultats + filtres actifs -->
                <?php $hasFilters = !empty($recherche) || !empty($filtre_enseignant) || $filtre !== 'tous'; ?>
                <?php if ($hasFilters): ?>
                    <div class="flex items-center gap-2 px-3 pb-3 flex-wrap">
                        <span class="text-xs text-slate-400">Filtres actifs :</span>

                        <?php if (!empty($recherche)): ?>
                            <span class="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 bg-blue-50 text-blue-700 rounded-full">
                                "<?= $t->e($recherche) ?>"
                            </span>
                        <?php endif; ?>

                        <?php if (!empty($filtre_enseignant)): ?>
                            <?php $nomEns = ''; foreach ($enseignants as $e) { if ($e['id_enseignant'] == $filtre_enseignant) { $nomEns = $e['nom'] . ' ' . $e['prenom']; break; } } ?>
                            <span class="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 bg-purple-50 text-purple-700 rounded-full">
                                <?= htmlspecialchars($nomEns) ?>
                            </span>
                        <?php endif; ?>

                        <span class="ml-auto text-xs text-slate-400">
                            <?= count($liste) ?> résultat<?= count($liste) > 1 ? 's' : '' ?>
                        </span>
                    </div>
                <?php else: ?>
                    <div class="flex items-center justify-end px-3 pb-3">
                        <span class="text-xs text-slate-400">
                            <?= count($liste) ?> résultat<?= count($liste) > 1 ? 's' : '' ?>
                        </span>
                    </div>
                <?php endif; ?>

            </form>
        </div>

