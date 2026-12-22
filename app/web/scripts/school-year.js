// L'année scolaire courante : l'API la calcule, toutes les pages lisent la même.
export async function fetchSchoolYear() {
    const response = await fetch('/api.php?path=/university/school-year');
    if (!response.ok) {
        throw new Error(`Response status: ${response.status}`);
    }
    return (await response.json()).annee_scolaire;
}
