// Composant des composantes essentielles
// Affiche la liste des composantes essentielles d'une compétence
// Props:
// - composanteEssentielle: Tableau des composantes essentielles
// Composants importés:
// - Aucun

/**
 * Composant des composantes essentielles
 * Affiche la liste des composantes essentielles d'une compétence
 *
 * @param {composanteEssentielle[]} composanteEssentielle - Tableau des composantes essentielles
 * @returns {JSX.Element} Composant React
 */
import { useI18n } from "@/lib/I18nProvider";

export default function ComposantesEssentielles({composantesEssentielles}:{composantesEssentielles: composanteEssentielle[]}){
    const { t } = useI18n();
    return (
        <div className={"w-2/4 px-1"}>
            <h4>{t("programs.essential_components_title")}</h4>
            <ul className={"list-disc list-inside"}>
                {composantesEssentielles.length > 0  ? composantesEssentielles.map((composante: composanteEssentielle) => (
                        <li key={composante.id_composante_essentielle}>{composante.libelle_composante_essentielle}</li>
                    )):
                    <p>{t("programs.no_essential_components")}</p>
                }
            </ul>
        </div>

    )
}
