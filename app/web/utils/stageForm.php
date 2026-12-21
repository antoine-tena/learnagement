<?php

// La saisie d'un stage refusé reste en session le temps d'un réaffichage : elle porte des données
// personnelles, et une adresse finit dans le journal d'Apache et dans l'historique.

const STAGE_FORM_SESSION_KEY = 'stage_form_input';
const STAGE_FORM_FIELDS = [
    'entreprise', 'intitule', 'nature', 'description', 'adresse', 'code_postal', 'ville', 'pays',
    'date_debut', 'date_fin', 'id_enseignant', 'id_etudiant',
];

/** @param array<mixed> $submitted */
function rememberStageForm(array $submitted): void
{
    $knownFields = array_intersect_key($submitted, array_flip(STAGE_FORM_FIELDS));
    $_SESSION[STAGE_FORM_SESSION_KEY] = array_filter($knownFields, 'is_string');
}

/**
 * La saisie à réafficher, rendue une seule fois.
 *
 * @return array<string, string>
 */
function takeStageForm(): array
{
    $input = $_SESSION[STAGE_FORM_SESSION_KEY] ?? [];
    forgetStageForm();
    return $input;
}

function forgetStageForm(): void
{
    unset($_SESSION[STAGE_FORM_SESSION_KEY]);
}

/** L'étudiant choisi sur la liste des stages : son numéro, la seule valeur lue dans l'adresse. */
function studentIdFromAddress(mixed $idEtudiant): string
{
    return is_string($idEtudiant) && ctype_digit($idEtudiant) ? $idEtudiant : '';
}
