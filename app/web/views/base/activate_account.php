<?php $t->extend('layouts/base'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('activate.title')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
  <div class="flex grow items-center justify-center">
    <div class="rounded-2xl shadow-lg p-8 w-full max-w-md space-y-5">
      <h1 class="text-xl font-semibold text-center"><?= $t->e(t('activate.title')) ?></h1>

      <?php if ($state === 'missing') : ?>
        <p class="text-center"><?= $t->e(t('activate.missing_token')) ?></p>
      <?php elseif ($state === 'invalid') : ?>
        <p class="text-center text-red-700" role="alert"><?= $t->e(t('activate.invalid_link')) ?></p>
      <?php else : ?>
        <?php if ($message !== null) : ?>
          <p class="text-center text-red-700" role="alert"><?= $t->e($message) ?></p>
        <?php endif; ?>
        <form action="<?= $t->e($t->router->href('activate-account-post')) ?>" method="POST" class="space-y-5">
          <?php foreach (['password' => 'activate.password_label', 'confirmation' => 'activate.confirmation_label'] as $field => $labelKey) : ?>
            <div>
              <label for="<?= $t->e($field) ?>" class="block mb-2 text-sm font-medium text-gray-700"><?= $t->e(t($labelKey)) ?></label>
              <input type="password" id="<?= $t->e($field) ?>" name="<?= $t->e($field) ?>" autocomplete="new-password" required
                     class="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-xl focus:ring-blue-500 focus:border-blue-500 block w-full p-3"/>
            </div>
          <?php endforeach; ?>
          <button type="submit" class="w-full text-white bg-blue-600 hover:bg-blue-700 focus:ring-4 focus:outline-none focus:ring-blue-300 font-semibold rounded-xl text-sm px-5 py-3 text-center transition-colors duration-200">
            <?= $t->e(t('activate.submit')) ?>
          </button>
        </form>
      <?php endif; ?>

      <p class="text-center">
        <a href="<?= $t->e($t->router->href('login')) ?>" class="text-sm text-blue-600 hover:underline"><?= $t->e(t('activate.back_to_login')) ?></a>
      </p>
    </div>
  </div>
<?php $t->endSlot(); ?>
