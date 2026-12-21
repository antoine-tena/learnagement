<?php
$options = $options ?? [];
$sizeClass = !empty($size) ? " select-" . htmlspecialchars($size) : "";
$wrapStyle = !empty($minWidth) ? ' style="min-width:' . htmlspecialchars($minWidth) . 'px"' : '';
$selectId = !empty($id) ? ' id="' . htmlspecialchars($id) . '"' : '';
$defaultText = $defaultText ?? t('common.select_options');
?>

<div class="input-wrap"<?= raw_html($wrapStyle) ?>>
    <?php if (!empty($label)): ?>
        <label class="input-label"><?= htmlspecialchars($label) ?></label>
    <?php endif; ?>

    <div class="select-wrap">
        <select<?= raw_html($selectId) ?> class="select<?= raw_html($sizeClass) ?>">
            <option value="<?= htmlspecialchars($defaultText) ?>" selected><?= htmlspecialchars($defaultText) ?></option>
            <?php foreach ($options as $opt): ?>
                <option><?= htmlspecialchars($opt) ?></option>
            <?php endforeach; ?>
        </select>
        <span class="select-chevron">▾</span>
    </div>
</div>
