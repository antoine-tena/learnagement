<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('mobility_admin.mobility_management_learnagement')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<section class="flex flex-col grow relative m-8 gap-6">
    <?php include __DIR__ . '/header_kpis.php'; ?>
    <?php include __DIR__ . '/map_section.php'; ?>
    <?php include __DIR__ . '/universities_panel.php'; ?>
    <?php include __DIR__ . '/procedure_modal.php'; ?>
    <?php include __DIR__ . '/wishes_modal.php'; ?>
    <?php include __DIR__ . '/campaign_modals.php'; ?>
</section>
<?php $t->endSlot(); ?>


<?php $t->startSlot('stylesheet'); ?>
<!-- Import Leaflet CSS -->
<link rel="stylesheet" href="/lib/leaflet@1.9.4/dist/leaflet.css" />
<link rel="stylesheet" href="/lib/leaflet.markercluster@1.5.3/dist/MarkerCluster.css" />
<link rel="stylesheet" href="/lib/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css" />
<link rel="stylesheet" href="/theme/mobility-map.css" />
<?php $t->endSlot(); ?>


<?php $t->startSlot('script.top'); ?>
<?php
$googleMapsApiKey = getenv('GOOGLE_MAPS_API_KEY') ?: ($_ENV['GOOGLE_MAPS_API_KEY'] ?? '');
?>
<!-- Import Leaflet JS -->
<script src="/lib/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="/lib/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>

<!-- Google Maps API pour Street View interactif, seulement avec une clé -->
<?php if ($googleMapsApiKey !== '') : ?>
    <script src="https://maps.googleapis.com/maps/api/js?key=<?= urlencode($googleMapsApiKey) ?>&libraries=places"></script>
<?php endif; ?>

<!-- Logic map dédiée -->
<script src="/theme/mobility-map-carousel.js"></script>
<script src="/theme/mobility-map-streetview/places.js"></script>
<script src="/theme/mobility-map-streetview/ui.js"></script>

<!-- ToDo : Déplacer dans un fichier global ex db.js -->

<script src="/lib/chart.js@4.6.3/dist/chart.umd.min.js"></script>
<script src="/lib/chartjs-plugin-datalabels@2.2.0/dist/chartjs-plugin-datalabels.min.js"></script>

<script>
    window.ENV = {
        USER_ID: <?= $t->js((string) $_SESSION['id']) ?>
    };
</script>
<?php $t->endSlot(); ?>

<?php $t->startSlot('script.bottom'); ?>
<script type="module" defer src="/scripts/mobility-admin/main.js"></script>
<?php $t->endSlot(); ?>
