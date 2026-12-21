<?php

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
        $idStage   = (int) $_POST['id_stage'];

        patch_stage($token,
            $idStage,
            $_POST['entreprise'],
            $_POST['intitule'],
            $_POST['description'],
            $adresse,           // null si vide
            $_POST['ville'],
            $codePostal,        // null si vide
            $pays,              // null si vide
            $_POST['date_debut'],
            $_POST['date_fin'],
            $_POST['nature'],
            $_POST['id_etudiant'],
            $idEnseignant);
        Alert::success(t('flash.internship_updated_successfully'));
    } catch (\Throwable $th) {
        // Ni le message ni le formulaire : ils peuvent porter des données personnelles.
        getLogger()->error('Internship not updated: ' . errorLogLine($th));
        if (!isset($params['error']))
            $params['error'] = t('flash.an_error_occurred_while_updating');
        Alert::error($params['error']);
    }
    $t->router->redirect('dashboard-stage');
