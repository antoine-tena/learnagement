<?php
// Default values
$label = $label ?? '';
$colorClass = !empty($color) ? " badge-" . htmlspecialchars($color) : "";
$dotClass = (!empty($dot) && $dot === true) ? " badge-dot" : "";
?>

<span class="badge<?= raw_html($colorClass) ?><?= raw_html($dotClass) ?>">
    <?= htmlspecialchars($label) ?>
</span>
