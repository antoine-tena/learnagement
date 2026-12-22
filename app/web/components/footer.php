<footer class="flex flex-col lg:flex-row place-items-center justify-between gap-4 p-4 bg-primary text-on-primary">
    <p class="hidden lg:block">© <?= date("Y") ?> USMB / Polytech Annecy Chambery / SCEM Info, All rights reserved.</p>
    <div class="flex justify-center gap-4">
        <!-- Add some other link (Insta ...) -->
        <a href="https://github.com/FlavienVernier/learnagement" target="_blank" class="flex align-center gap-2 h-5">
            <?= $t->asset("github-mark.svg") ?>
        </a>
        <a href="https://www.univ-smb.fr/polytech/formation/informatique-donnees-usages/" target="_blank" class="flex align-center gap-2 h-5">
            <?= $t->asset("Logo_Polytech_short.svg") ?>
        </a>
        <a href="https://www.univ-smb.fr/scem/formations/departement-dinformatique/" target="_blank" class="flex align-center gap-2 h-5">
            <?= $t->asset("Logo_Universite_Savoie_Mont_Blanc_2015.svg") ?>
        </a>
    </div>
    <?= $t->component('legal_links') ?>
    <p class="lg:hidden">© <?= date("Y") ?> Polytech Annecy Chambery, All rights reserved.</p>
</footer>
