<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('internship_form.new_internship_form')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>

<?php
    $token = $user["jwt_token"];
    // Seulement les étudiants du périmètre de l'utilisateur (déjà triés par nom, prénom)
    $etudiants = get_etudiants_stage_assignable($token);

    $enseignants = get_enseignants($token);

    $saisie = takeStageForm();
    $selectedStudentId = $saisie['id_etudiant'] ?? studentIdFromAddress($_GET['id_etudiant'] ?? null);
?>

<!-- En-tête -->
<div class="mb-8">
    <h1 class="text-2xl font-medium text-[#0f2744] mb-1"><?= $t->e(t('internship_form.new_internship')) ?></h1>
    <p class="text-sm text-slate-500"><?= $t->e(t('internship_form.fill_in_the_internship_information')) ?></p>
</div>

<form method="POST" action="<?= $t->e($t->router->href('dashboard-create-stage-post')) ?>">

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">

        <!-- Colonne principale -->
        <div class="lg:col-span-2 space-y-5">

            <!-- Entreprise -->
            <div class="bg-white border border-black/8 rounded-xl p-5">
                <h2 class="text-sm font-medium text-[#0f2744] mb-4 flex items-center gap-2">
                    <div class="w-6 h-6 rounded-md bg-blue-50 flex items-center justify-center">
                        <svg width="13" height="13" fill="none" viewBox="0 0 24 24"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" stroke="#1b6ca8" stroke-width="1.8"/><polyline points="9 22 9 12 15 12 15 22" stroke="#1b6ca8" stroke-width="1.8"/></svg>
                    </div>
                    <?= $t->e(t('internship_form.company')) ?>
                </h2>

                <div class="space-y-4">
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div class="sm:col-span-2">
                            <label class="block text-xs font-medium text-slate-600 mb-1.5" for="entreprise">
                                <?= $t->e(t('internship_form.company_name')) ?> <span class="text-red-500">*</span>
                            </label>
                            <input type="text" id="entreprise" name="entreprise" required
                                   maxlength="100"
                                   placeholder="<?= $t->e(t('internship_form.e_g_schneider_electric')) ?>"
                                   value="<?= htmlspecialchars($saisie['entreprise'] ?? '') ?>"
                                   class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                        </div>

                        <div>
                            <label class="block text-xs font-medium text-slate-600 mb-1.5" for="intitule">
                                <?= $t->e(t('internship_form.job_title')) ?> <span class="text-red-500">*</span>
                            </label>
                            <input type="text" id="intitule" name="intitule" required
                                   maxlength="255"
                                   placeholder="<?= $t->e(t('internship_form.e_g_back_end_developer')) ?>"
                                   value="<?= htmlspecialchars($saisie['intitule'] ?? '') ?>"
                                   class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                        </div>

                        <div>
                            <label class="block text-xs font-medium text-slate-600 mb-1.5" for="nature">
                                <?= $t->e(t('internship_form.internship_type')) ?> <span class="text-red-500">*</span>
                            </label>
                            <input type="text" id="nature" name="nature" required
                                    maxlength="50"
                                    placeholder="<?= $t->e(t('internship_form.e_g_building_a_website')) ?>"
                                    value="<?= htmlspecialchars($saisie['nature'] ?? '') ?>"
                                    class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                        </div>
                    </div>

                    <div>
                        <label class="block text-xs font-medium text-slate-600 mb-1.5" for="description">
                            <?= $t->e(t('internship_form.description')) ?> <span class="text-red-500">*</span>
                        </label>
                        <textarea id="description" name="description" required rows="4"
                                  placeholder="<?= $t->e(t('internship_form.describe_the_tasks_context_and')) ?>"
                                  class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400 resize-none"
                        ><?= htmlspecialchars($saisie['description'] ?? '') ?></textarea>
                    </div>
                </div>
            </div>

            <!-- Adresse -->
            <div class="bg-white border border-black/8 rounded-xl p-5">
                <h2 class="text-sm font-medium text-[#0f2744] mb-4 flex items-center gap-2">
                    <div class="w-6 h-6 rounded-md bg-amber-50 flex items-center justify-center">
                        <svg width="13" height="13" fill="none" viewBox="0 0 24 24"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" stroke="#d97706" stroke-width="1.8"/><circle cx="12" cy="10" r="3" stroke="#d97706" stroke-width="1.8"/></svg>
                    </div>
                    <?= $t->e(t('internship_form.location')) ?>
                    <span class="text-xs font-normal text-slate-400"><?= $t->e(t('internship_form.optional')) ?></span>
                </h2>

                <div class="space-y-4">
                    <div>
                        <label class="block text-xs font-medium text-slate-600 mb-1.5" for="adresse"><?= $t->e(t('internship_form.address')) ?></label>
                        <input type="text" id="adresse" name="adresse"
                               maxlength="190"
                               placeholder="<?= $t->e(t('internship_form.e_g_35_rue_joseph')) ?>"
                               value="<?= htmlspecialchars($saisie['adresse'] ?? '') ?>"
                               class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        <div>
                            <label class="block text-xs font-medium text-slate-600 mb-1.5" for="code_postal"><?= $t->e(t('internship_form.postcode')) ?></label>
                            <input type="text" id="code_postal" name="code_postal"
                                   maxlength="10"
                                   placeholder="<?= $t->e(t('internship_form.e_g_92500')) ?>"
                                   value="<?= htmlspecialchars($saisie['code_postal'] ?? '') ?>"
                                   class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                        </div>

                        <div>
                            <label class="block text-xs font-medium text-slate-600 mb-1.5" for="ville"><?= $t->e(t('internship_form.city')) ?> <span class="text-red-500">*</span></label>
                            <input type="text" id="ville" name="ville" required
                                   maxlength="38"
                                   placeholder="<?= $t->e(t('internship_form.e_g_rueil_malmaison')) ?>"
                                   value="<?= htmlspecialchars($saisie['ville'] ?? '') ?>"
                                   class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                        </div>

                        <div>
                            <label class="block text-xs font-medium text-slate-600 mb-1.5" for="pays"><?= $t->e(t('internship_form.country')) ?></label>
                            <input type="text" id="pays" name="pays"
                                   maxlength="38"
                                   placeholder="<?= $t->e(t('internship_form.e_g_france')) ?>"
                                   value="<?= htmlspecialchars($saisie['pays'] ?? 'France') ?>"
                                   class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors placeholder-slate-400">
                        </div>
                    </div>
                </div>
            </div>

        </div>

        <!-- Colonne latérale -->
        <div class="space-y-5">

            <!-- Dates -->
            <div class="bg-white border border-black/8 rounded-xl p-5">
                <h2 class="text-sm font-medium text-[#0f2744] mb-4 flex items-center gap-2">
                    <div class="w-6 h-6 rounded-md bg-green-50 flex items-center justify-center">
                        <svg width="13" height="13" fill="none" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2" stroke="#16a34a" stroke-width="1.8"/><line x1="3" y1="10" x2="21" y2="10" stroke="#16a34a" stroke-width="1.8"/><line x1="8" y1="2" x2="8" y2="6" stroke="#16a34a" stroke-width="1.8" stroke-linecap="round"/><line x1="16" y1="2" x2="16" y2="6" stroke="#16a34a" stroke-width="1.8" stroke-linecap="round"/></svg>
                    </div>
                    <?= $t->e(t('internship_form.period')) ?>
                </h2>

                <div class="space-y-3">
                    <div>
                        <label class="block text-xs font-medium text-slate-600 mb-1.5" for="date_debut">
                            <?= $t->e(t('internship_form.start_date')) ?> <span class="text-red-500">*</span>
                        </label>
                        <input type="date" id="date_debut" name="date_debut" required
                               value="<?= htmlspecialchars($saisie['date_debut'] ?? '') ?>"
                               class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors">
                    </div>

                    <div>
                        <label class="block text-xs font-medium text-slate-600 mb-1.5" for="date_fin">
                            <?= $t->e(t('internship_form.end_date')) ?> <span class="text-red-500">*</span>
                        </label>
                        <input type="date" id="date_fin" name="date_fin" required
                               value="<?= htmlspecialchars($saisie['date_fin'] ?? '') ?>"
                               class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors">
                    </div>

                    <!-- Indicateur durée -->
                    <div id="duree-indicator" class="hidden bg-green-50 border border-green-100 rounded-lg px-3 py-2 text-center">
                        <p class="text-xs text-green-700" id="duree-label">—</p>
                    </div>
                </div>
            </div>

            <!-- Encadrant -->
            <div class="bg-white border border-black/8 rounded-xl p-5">
                <h2 class="text-sm font-medium text-[#0f2744] mb-4 flex items-center gap-2">
                    <div class="w-6 h-6 rounded-md bg-purple-50 flex items-center justify-center">
                        <svg width="13" height="13" fill="none" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4" stroke="#9333ea" stroke-width="1.8"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" stroke="#9333ea" stroke-width="1.8" stroke-linecap="round"/></svg>
                    </div>
                    <?= $t->e(t('internship_form.polytech_supervisor')) ?>
                    <span class="text-xs font-normal text-slate-400"><?= $t->e(t('internship_form.optional')) ?></span>
                </h2>

                <div>
                    <label class="block text-xs font-medium text-slate-600 mb-1.5" for="id_enseignant"><?= $t->e(t('internship_form.teacher_supervisor')) ?></label>
                    <select id="id_enseignant" name="id_enseignant"
                            class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors">
                        <option value=""><?= $t->e(t('internship_form.none')) ?></option>
                        <?php foreach ($enseignants as $ens): ?>
                            <option value="<?= $t->e($ens['id_enseignant']) ?>"
                                <?= ($saisie['id_enseignant'] ?? '') == $ens['id_enseignant'] ? 'selected' : '' ?>>
                                <?= htmlspecialchars($ens['nom'] . ' ' . $ens['prenom']) ?>
                            </option>
                        <?php endforeach; ?>
                    </select>
                </div>
            </div>

            <!-- Étudiant -->
            <div class="bg-white border border-black/8 rounded-xl p-5">
                <h2 class="text-sm font-medium text-[#0f2744] mb-4 flex items-center gap-2">
                    <div class="w-6 h-6 rounded-md bg-blue-50 flex items-center justify-center">
                        <svg width="13" height="13" fill="none" viewBox="0 0 24 24"><path d="M22 10v6M2 10l10-5 10 5-10 5z" stroke="#1b6ca8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 12v5c3 3 9 3 12 0v-5" stroke="#1b6ca8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    </div>
                    <?= $t->e(t('internship_form.student')) ?>
                </h2>

                <div>
                    <label class="block text-xs font-medium text-slate-600 mb-1.5" for="id_etudiant">
                        <?= $t->e(t('internship_form.student_concerned')) ?> <span class="text-red-500">*</span>
                    </label>
                    <select id="id_etudiant" name="id_etudiant" required
                            class="w-full text-sm text-[#0f2744] bg-slate-50 border border-black/10 rounded-lg px-3 py-2.5 outline-none focus:border-blue-500 focus:bg-white transition-colors">
                        <option value="" disabled <?= $selectedStudentId === '' ? 'selected' : '' ?>><?= $t->e(t('internship_form.select')) ?></option>
                        <?php foreach ($etudiants as $etu): ?>
                            <option value="<?= $t->e($etu['id_etudiant']) ?>"
                                <?= $selectedStudentId == $etu['id_etudiant'] ? 'selected' : '' ?>>
                                <?= htmlspecialchars($etu['nom'] . ' ' . $etu['prenom'] . ' (' . $etu['filiere'] . ' ' . $etu['annee'] . ')') ?>
                            </option>
                        <?php endforeach; ?>
                    </select>
                    <?php if (empty($etudiants)): ?>
                        <p class="text-xs text-red-500 mt-1.5">
                            <?= $t->e(t('internship_form.no_student_you_have_no')) ?>
                        </p>
                    <?php endif; ?>
                </div>
            </div>

            <!-- Actions -->
            <div class="flex flex-col gap-2">
                <button type="submit"
                        class="w-full bg-[#0f2744] hover:bg-[#1a3a5c] text-white text-sm font-medium px-4 py-2.5 rounded-xl transition-colors flex items-center justify-center gap-2">
                    <svg width="14" height="14" fill="none" viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    <?= $t->e(t('internship_form.create_the_internship')) ?>
                </button>
                <a href="<?= $t->e($t->router->href('dashboard-stage')) ?>"
                   class="w-full text-center text-sm text-slate-500 hover:text-slate-700 bg-slate-100 hover:bg-slate-200 px-4 py-2.5 rounded-xl transition-colors">
                    <?= $t->e(t('internship_form.cancel')) ?>
                </a>
            </div>

        </div>
    </div>

</form>

<script>
    const debut = document.getElementById('date_debut');
    const fin   = document.getElementById('date_fin');
    const box   = document.getElementById('duree-indicator');
    const label = document.getElementById('duree-label');

    function updateDuree() {
        if (!debut.value || !fin.value) { box.classList.add('hidden'); return; }
        const d1 = new Date(debut.value), d2 = new Date(fin.value);
        const jours = Math.round((d2 - d1) / 86400000);
        if (jours <= 0) { box.classList.add('hidden'); return; }
        const semaines = Math.floor(jours / 7);
        box.classList.remove('hidden');
        const plural = (count, one, many) => tr(count > 1 ? `duration.${many}` : `duration.${one}`, { count });
        label.textContent = semaines > 0
            ? tr('duration.weeks_and_days', {
                weeks: plural(semaines, 'week', 'weeks'),
                days: plural(jours % 7, 'day', 'days'),
                total: jours,
            })
            : tr('duration.days_only', { days: plural(jours, 'day', 'days') });
    }

    debut.addEventListener('change', updateDuree);
    fin.addEventListener('change', updateDuree);
</script>
<?php $t->endSlot(); ?>
