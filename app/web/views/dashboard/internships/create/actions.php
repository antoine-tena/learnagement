<?php
    /////////////////
    // WARNING !!!!
    // Direct SQL queries are deprecated. Use backend API endpoints instead.
    /////////////////
    $token = $user["jwt_token"];
    $params = [];
    try {
        $dateDebut = new DateTime($_POST['date_debut']);
        $dateFin = new DateTime($_POST['date_fin']);
        if ($dateDebut > $dateFin) {
            $params['error'] = t('flash.the_start_date_is_after');
            throw new Exception(t('flash.the_start_date_is_after'));
        }

        $adresse      = $_POST['adresse'] !== '' ? $_POST['adresse'] : null;
        $codePostal   = $_POST['code_postal'] !== '' ? $_POST['code_postal'] : null;
        $pays         = $_POST['pays'] !== '' ? $_POST['pays'] : null;
        $idEnseignant = $_POST['id_enseignant'] !== '' ? (int) $_POST['id_enseignant'] : null;
        $idEtudiant   = (int) $_POST['id_etudiant'];

        post_stage($token,
            $_POST['entreprise'],
            $_POST['intitule'],
            $_POST['description'],
            $adresse,
            $_POST['ville'],
            $codePostal,
            $pays,
            $_POST['date_debut'],
            $_POST['date_fin'],
            $_POST['nature'],
            $idEtudiant,
            $idEnseignant );
        forgetStageForm();
        Alert::success(t('flash.internship_created_successfully'));
    } catch (\Throwable $th) {
        // Ni le message ni le formulaire : ils peuvent porter des données personnelles.
        getLogger()->error('Internship not created: ' . errorLogLine($th));
        // 409 : l'étudiant a déjà un stage qui commence ce jour-là.
        if (!isset($params['error']))
            $params['error'] = $th->getCode() === 409
                ? t('flash.internship_start_date_taken')
                : t('flash.an_error_occurred_while_creating');
        Alert::error($params['error']);
        rememberStageForm($_POST);
    }
    $t->router->redirect('dashboard-create-stage');
