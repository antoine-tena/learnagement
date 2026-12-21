<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?>Carte de Mobilité — Learnagement<?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<section class="relative flex-1 min-h-[70vh]">
<?php require __DIR__ . '/mobility-map-shared/map-overlays.php'; ?>
<?php require __DIR__ . '/mobility-map/controls.php'; ?>
<?php require __DIR__ . '/mobility-map-shared/campaign-closed-banner.php'; ?>
</section>
<?php $t->endSlot(); ?>


<?php $t->startSlot('stylesheet'); ?>
<!-- Import Leaflet CSS -->
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="
crossorigin=""/>
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css" />
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css" />
<link rel="stylesheet" href="/theme/mobility-map.css" />
<?php $t->endSlot(); ?>


<?php $t->startSlot('script.top'); ?>
<?php
    $googleMapsApiKey = getenv('GOOGLE_MAPS_API_KEY') ?: ($_ENV['GOOGLE_MAPS_API_KEY'] ?? '');
?>
<!-- Import Leaflet JS -->
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
    integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="
    crossorigin="">
</script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>

<!-- Google Maps API pour Street View interactif -->
<script src="https://maps.googleapis.com/maps/api/js?key=<?= urlencode($googleMapsApiKey) ?>&libraries=places"></script>

<!-- Logic map dédiée -->
<script src="/theme/mobility-map-carousel.js"></script>
<script src="/theme/mobility-map-streetview.js"></script>

<!-- ToDo : Déplacer dans un fichier global ex db.js -->
<script>
    window.ENV = {
        USER_ID: "<?= $_SESSION["id"] ?>"
    };
    console.log("Environnement chargé :", window.ENV);
</script>
<?php $t->endSlot(); ?>

<?php $t->startSlot('script.bottom'); ?>
<script type="module" defer>
<?php require __DIR__ . '/mobility-map-shared/script/map-setup.php'; ?>
<?php require __DIR__ . '/mobility-map/script/fetchers.php'; ?>
<?php require __DIR__ . '/mobility-map/script/campaign-and-assignment.php'; ?>
<?php require __DIR__ . '/mobility-map-shared/script/wishes-list.php'; ?>
<?php require __DIR__ . '/mobility-map-shared/script/popup.php'; ?>
<?php require __DIR__ . '/mobility-map-shared/script/wish-actions.php'; ?>
<?php require __DIR__ . '/mobility-map/script/map-update.php'; ?>
<?php require __DIR__ . '/mobility-map-shared/script/quota-and-start.php'; ?>
</script>
<?php $t->endSlot(); ?>