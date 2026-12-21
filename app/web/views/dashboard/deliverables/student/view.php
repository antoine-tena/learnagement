<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('deliverables.deliverable_learnagement')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<?php
    $token = $user["jwt_token"];
    $id = $user['id'];

    $rendus = get_rendus_etudiant($token, $id);
?>

<div class="p-4 space-y-8">
    <!-- Titre principal -->
    <h1 class="text-3xl font-bold text-gray-800 border-b pb-3">
        <?= $t->e(t('deliverables.students')) ?>
    </h1>

    <!-- Sous-titre -->
    <h2 class="text-2xl font-semibold text-blue-700">
        <?= $t->e(t('deliverables.assignments_to_hand_in')) ?>
    </h2>

    <?php if (empty($rendus)): ?>
        <p class="text-gray-600">
            <?= $t->e(t('deliverables.no_assignment_to_hand_in')) ?>
        </p>
    <?php else: ?>
        <!-- Formulaire des rendus -->
        <form method="post" action="?page=accueil&section=rendus_etudiants"
              class="bg-white rounded-xl shadow p-6 space-y-4">

            <?php foreach ($rendus as $rendu): ?>
                <label class='flex items-start gap-3 p-3 border rounded-lg hover:bg-gray-50 cursor-pointer'>
                    <input
                        type='checkbox'
                        name='checkbox[]'
                        value='<?= $t->e($rendu['id']) ?>'
                        class='mt-1 h-5 w-5 text-blue-600 rounded border-gray-300 focus:ring-blue-500'
                    >
                    <div>
                        <p class='font-medium text-gray-800'>
                            <?= htmlspecialchars($rendu['description']) ?>
                        </p>
                        <p class='text-sm text-gray-500'>
                            <?= $t->e(t('deliverables.due_before', ['date' => $rendu['date']])) ?>
                        </p>
                    </div>
                </label>
            <?php endforeach; ?>

            <!-- Bouton de validation -->
            <div class="pt-4">
                <button
                    type="submit"
                    class="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-6 py-2 rounded-lg transition disabled:opacity-50"
                >
                    <?= $t->e(t('deliverables.confirm_finished_items')) ?>
                </button>
            </div>
        </form>
    <?php endif; ?>
</div>
<?php $t->endSlot(); ?>
