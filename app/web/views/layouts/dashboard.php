<?php $t->extend('layouts/global'); ?>

<?php $t->startSlot('body'); ?>
<?php
    $urls = [
        ["type" => "item", "label" => t('nav.dashboard'), "url" => $t->router->href('dashboard'), "icon" => $t->asset('icons/square2x2.svg')],
        ["type" => "section", "label" => t('nav.main'), "items" => []],
        ["type" => "section", "label" => t('nav.internships'), "items" => []],
        ["type" => "section", "label" => t('nav.international'), "items" => []],
        ["type" => "section", "label" => t('nav.administration'), "items" => [
            ["type" => "item", "label" => t('nav.resources'), "url" => $t->router->href('dashboard-ressource'), "icon" => $t->asset('icons/file.svg')],
            ["type" => "item", "label" => t('nav.directory'), "url" => $t->router->href('dashboard-annuaire'), "icon" => $t->asset('icons/list.svg')],
        ]],
        ["type" => "split"],
        ["type" => "item", "label" => t('nav.dashboard_dash'), "url" => $t->router->href('dashboard-python'), "icon" => $t->asset('icons/console.svg')],
    ];
    if (getenv("ENV") !== "prod"){
        $urls[] = ["type" => "item", "label" => t('nav.dashboard_nextjs'), "url" => $t->router->href('dashboard-nextjs'), "icon" => $t->asset('icons/console.svg')];
    }
    $urls[] = ["type" => "item", "label" => t('auth.logout_button'), "url" => $t->router->href('logout'), "icon" => $t->asset('icons/out-door.svg')];
    if ($user && $user['type'] === 'etudiant') {
        $urls[1]['items'][] = ["type" => "item", "label" => t('nav.profile'), "url" => $t->router->href('dashboard-profile'), "icon" => $t->asset('icons/user-circle.svg')];
        $urls[1]['items'][] = ["type" => "item", "label" => t('nav.deliverables'), "url" => $t->router->href('dashboard-rendus-student'), "icon" => $t->asset('icons/file.svg')];
        $urls[3]['items'][] = ["type" => "item", "label" => t('nav.mobility_map'), "url" => $t->router->href('dashboard-mobility-map'), "icon" => $t->asset('icons/map.svg')];
    }
    /*if ($user && $user['type'] !== 'etudiant') {
        $urls[2]['items'][] = ["type" => "dropdown", "label" => t('nav.internship'), "icon" => $t->asset('icons/company.svg'), "items" => [
            ["type" => "item", "label" => t('nav.manage_internships'), "url" => $t->router->href('dashboard-stage')],
            ["type" => "item", "label" => t('nav.new_internship'),     "url" => $t->router->href('dashboard-create-stage')],
        ]];
    }*/

    if ($user && $user['type'] === 'enseignant') {
        $urls[2]['items'][] = ["type" => "dropdown", "label" => t('nav.internship'), "icon" => $t->asset('icons/company.svg'), "items" => [
            ["type" => "item", "label" => t('nav.manage_internships'), "url" => $t->router->href('dashboard-stage')],
            ["type" => "item", "label" => t('nav.new_internship'),     "url" => $t->router->href('dashboard-create-stage')],
        ]];
        // Not Yet operational
        //$urls[1]['items'][] = ["type" => "item", "label" => t('nav.deliverables'), "url" => $t->router->href('dashboard-rendus-enseignant'), "icon" => $t->asset('icons/file.svg')];
        $urls[3]['items'][] = ["type" => "item", "label" => t('nav.mobility_admin'), "url" => $t->router->href('dashboard-mobility-admin'), "icon" => $t->asset('icons/map.svg')];
    }

    if ($user && $user['type'] === 'administratif') {
        $urls[2]['items'][] = ["type" => "dropdown", "label" => t('nav.internship'), "icon" => $t->asset('icons/company.svg'), "items" => [
            ["type" => "item", "label" => t('nav.manage_internships'), "url" => $t->router->href('dashboard-stage')],
            ["type" => "item", "label" => t('nav.new_internship'),     "url" => $t->router->href('dashboard-create-stage')],
        ]];
        $urls[3]['items'][] = ["type" => "item", "label" => t('nav.mobility_admin'), "url" => $t->router->href('dashboard-mobility-admin'), "icon" => $t->asset('icons/map.svg')];
    }
    if ($user && $user['type'] !== 'administratif') {
        $urls[1]['items'][] = ["type" => "item", "label" => t('nav.module_dependencies'), "url" => $t->router->href('dashboard-dependance-module'), "icon" => $t->asset('icons/dependance_module.svg')];
    }

    $visibleProjects = function_exists('getVisibleProjects') ? getVisibleProjects($user) : [];
    if (!empty($visibleProjects)) {
        $projectItems = [];
        foreach ($visibleProjects as $project) {
            $projectItems[] = [
                "type" => "item",
                "label" => $project['title'],
                "url" => $t->router->href('project-open', ['name' => $project['name']]),
                "icon" => $t->asset('icons/console.svg'),
            ];
        }
        $urls[] = ["type" => "section", "label" => t('nav.projects'), "items" => $projectItems];
    }
?>
<?= $t->slot('script.top') ?>
<main class="min-h-screen flex flex-col">
    <?= $t->component("sidebar", props: ["urls" => $urls]) ?>
    <div class="p-4 sm:ml-64 flex flex-col grow">
        <?= $t->slot('content', '<p class="p-8 text-gray-500">' . $t->e(t('common.no_content')) . '</p>') ?>
        <footer class="mt-6">
            <?= $t->component('legal_links') ?>
        </footer>
    </div>
</main>
<?= $t->slot('script.bottom') ?>
<?php $t->endSlot(); ?>
