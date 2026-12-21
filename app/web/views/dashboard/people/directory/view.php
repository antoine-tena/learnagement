<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('directory.staff_list_learnagement')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('stylesheet'); ?>
    <style>
        <?= $t->stylesheet("dashboard/people/directory/style") ?>
    </style>
<?php $t->endSlot(); ?>

<?php $t->startSlot('script.bottom'); ?>
    <script>
        <?= $t->script("liste_personnel") ?>
    </script>
<?php $t->endSlot(); ?>

<?php
    $token = $user["jwt_token"];
    $list = $_GET['list'] ?? null;

    if ($list === 'prof') {
        // récupération via API
        $rows = get_enseignants($token);
        if (isset($_POST["query"]) && !empty($_POST["query"])) {
            $query = mb_strtolower($_POST["query"]);
            $rows = array_filter($rows, function($row) use ($query) {
                return strpos(mb_strtolower($row["mail"]), $query) !== false;
            });
        }
    } elseif ($list === 'etu') {
        // récupération via API
        $url = get_python_backend_url("etudiants/");
        $rows = get_endpoint($url, $token);
    }
?>

<?php $t->startSlot('content'); ?>
    <?php if (!empty($list)) : ?>
        <?php if ($list == 'prof') : ?>
            <form method='post' action='?list=prof'>
                <input type='text' name='query' placeholder='<?= $t->e(t('directory.enter_a_search')) ?>'>*
                <input class='bouton' type='submit' name='bouton_recherche' value='<?= $t->e(t('directory.search')) ?>'>
                <a href='<?= $t->e($t->router->href('dashboard-annuaire')) ?>' class='bouton'><?= $t->e(t('directory.back')) ?></a>
            </form>
        <?php elseif ($list == 'etu') : ?>
            <form method='post' action='?list=etu'>
                <label id='formulaire'><?= $t->e(t('directory.search_for_a_student')) ?></label>
                <div id='conteneur_recherche'>
                    <div id='barre_recherche'>
                        <input type='text' id='search_input' placeholder='<?= $t->e(t('directory.e_g_dupont')) ?>'>
                        <button type='button' id='btn_recherche' class='bouton'><?= $t->e(t('directory.search')) ?></button>
                        <a href='<?= $t->e($t->router->href('dashboard-annuaire')) ?>' class='bouton'><?= $t->e(t('directory.back')) ?></a>
                    </div>
                </div>
            </form>
        <?php else : ?>
            <p id='erreur_recherche'><?= $t->e(t('directory.no_category_matches_the_search')) ?></p>
        <?php endif; ?>

        <?php if (!empty($rows)) : ?>
            <div class='conteneur_grid'>
                <div id='<?= $list == 'prof' ? 'enseignants' : 'etudiants' ?>'>
                    <?php foreach ($rows as $row) : ?>
                        <div class='<?= $list == 'prof' ? 'enseignant' : 'etudiant' ?>'>
                            <div id='<?= $list == 'prof' ? 'info_prof' : 'info_etu' ?>'>
                                <?= $t->e($row['nom'] . ' ' . $row['prenom']) ?>
                            </div>
                            <a id='<?= $list == 'prof' ? 'mail_prof' : 'mail_etu' ?>' href='<?= $t->mailto((string) $row['mail']) ?>'>
                                <?= $t->e($row['mail']) ?>
                            </a>
                            <?php if ($list != 'prof') : ?>
                                <p id='annee_filiere'>
                                    <?= $t->e($row['promo']) ?>
                                </p>
                            <?php endif; ?>
                            <?php
                                $pictureDir = getenv($list == 'prof' ? 'PERS_TROMBI_DIR' : 'ETU_TROMBI_DIR');
                                $pictureName = strtolower($row['nom']) . '_' . strtolower($row['prenom']) . '.jpg';
                                $defaultPicture = (string) getenv('DEFAULT_TROMBI_PICTURE');
                            ?>
                            <div id='<?= $list == 'prof' ? 'photo_prof' : 'photo_etu' ?>'>
                                <img src='<?= $t->e($pictureDir . rawurlencode($pictureName)) ?>'
                                     onerror="this.src=<?= $t->e($t->js($defaultPicture)) ?>; this.onerror=null;"
                                     alt='<?= $t->e($pictureDir . $pictureName . ' or default image not found') ?>'>
                            </div>
                        </div>
                    <?php endforeach; ?>
                </div>
            </div>
        <?php else : ?>
            <p id='erreur_recherche'><?= $t->e(t('directory.no_result_matches_the_search')) ?></p>
        <?php endif; ?>

        <div id='pagination'>
            <button id='btn_prev' class='bouton'><?= $t->e(t('directory.previous')) ?></button>
            <span id='page_info'></span>
            <button id='btn_next' class='bouton'><?= $t->e(t('directory.next')) ?></button>
        </div>

    <?php else : ?>
        <div id='choix_liste'>
            <label id='formulaire'><?= $t->e(t('directory.select_the_list_to_display')) ?></label>
            <div class='choice-container'>
                <a href='?list=prof' class='choice-card'>
                    <span><?= $t->e(t('directory.teachers')) ?></span>
                </a>
                <a href='?list=etu' class='choice-card'>
                    <span><?= $t->e(t('directory.students')) ?></span>
                </a>
            </div>
        </div>
    <?php endif; ?>
<?php $t->endSlot(); ?>
