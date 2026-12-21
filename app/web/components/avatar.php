<?php
// Default values
$size = $size ?? 'md';
$initials = $initials ?? '';
$colorClass = !empty($color) ? " avatar-" . htmlspecialchars($color) : "";
$tooltipAttr = !empty($tooltip) ? " data-tooltip=\"" . htmlspecialchars($tooltip) . "\"" : "";
?>

<div class="avatar avatar-<?= htmlspecialchars($size) ?><?= raw_html($colorClass) ?>"<?= raw_html($tooltipAttr) ?>>
    <?= htmlspecialchars($initials) ?>
</div>
