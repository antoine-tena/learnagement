<?php
$tabs = $tabs ?? [];
$typeClass = (!empty($type) && $type === 'pill') ? ' tabs-pill' : '';
$styleAttr = !empty($style) ? ' style="' . htmlspecialchars($style) . '"' : '';

// Create a default group ID if one isn't provided, so the JS still works
$groupId = $groupId ?? 'tab-group-' . uniqid();
?>

<div class="tabs<?= raw_html($typeClass) ?>" role="tablist"<?= raw_html($styleAttr) ?>>
    <?php foreach ($tabs as $tab): ?>
        <?php
        $isActive = (!empty($tab['active']) && $tab['active'] === true) ? ' active' : '';
        // Allow custom onclick, otherwise default to the setTab function from your JS
        $onclick = !empty($tab['onclick']) ? $tab['onclick'] : 'setTab(this, ' . $t->js($groupId) . ')';
        $label = $tab['label'] ?? '';
        ?>
        <button class="tab<?= raw_html($isActive) ?>" onclick="<?= raw_html($t->e($onclick)) ?>">
            <?= $t->e($label) ?>
        </button>
    <?php endforeach; ?>

    <script>
        /* ── Tabs ── */
        function setTab(btn, group) {
            const parent = btn.closest('[role="tablist"]');
            parent.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            btn.classList.add('active');
        }
    </script>
</div>
