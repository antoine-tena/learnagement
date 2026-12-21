<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('internships.internship_management')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>

<?php
    $token = $user["jwt_token"];

    $enseignants = get_enseignants($token);

//$etudiants = get_stages($token);
$etudiants = get_stages2($token);

$total       = count($etudiants);
$sans_stage  = array_values(array_filter($etudiants, fn($e) => $e['status'] === 'no-internship'));
$sans_tuteur = array_values(array_filter($etudiants, fn($e) => $e['status'] === 'pending'));
$complets    = array_values(array_filter($etudiants, fn($e) => $e['status'] === 'completed'));

// Une recherche arrive par POST, les filtres des compteurs par l'adresse.
$saisie = $_SERVER['REQUEST_METHOD'] === 'POST' ? $_POST : $_GET;
$filtre    = $saisie['filtre'] ?? 'tous';
$recherche = (string) ($_POST['q'] ?? '');
$filtre_enseignant = $saisie['id_enseignant'] ?? '';

$liste = match($filtre) {
    'sans_stage'  => $sans_stage,
    'sans_tuteur' => $sans_tuteur,
    'complet'     => $complets,
    default       => $etudiants,
};

if ($recherche !== '' || $filtre_enseignant !== '') {
    $liste = array_values(array_filter($liste, function($e) use ($recherche, $filtre_enseignant) {
        // Filtre enseignant — doit correspondre exactement si renseigné
        if ($filtre_enseignant !== '' && (string)($e['id_enseignant'] ?? '') !== $filtre_enseignant)
            return false;

        // Filtre recherche — au moins un champ doit correspondre si renseigné
        if ($recherche !== '') {
            $q = mb_strtolower($recherche);
            $match =
                str_contains(mb_strtolower($e['student_fullname'] ?? ''), $q) ||
                str_contains(mb_strtolower($e['mail']             ?? ''), $q) ||
                str_contains(mb_strtolower($e['filiere']          ?? ''), $q) ||
                str_contains(mb_strtolower($e['entreprise']       ?? ''), $q);
            if (!$match)
                return false;
        }
        return true;
    }));
}
?>
<section class="flex flex-col grow relative m-8">
    <div>
        <?php include __DIR__ . '/kpis_toolbar.php'; ?>
        <?php include __DIR__ . '/table.php'; ?>
    </div>

    <?php include __DIR__ . '/modals.php'; ?>
</section>
<?php $t->endSlot(); ?>
