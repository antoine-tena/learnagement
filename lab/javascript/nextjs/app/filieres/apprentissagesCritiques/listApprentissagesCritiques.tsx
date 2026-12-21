// Composant de la liste des apprentissages critiques
// Affiche la liste des apprentissages critiques d'une compétence
// Props:
// - idCompetence: Identifiant de la compétence
// Composants importés:
// - plus, moins: Images pour les boutons d'expansion
// - ModulesOfApprentissageCritique: Liste des modules associés aux apprentissages critiques

import axios from "axios";

import { useEffect, useState} from "react";
import plus from "@/public/plus.png"
import moins from "@/public/signe-moins-dune-ligne-en-position-horizontale.png"

import ModulesOfApprentissageCritique from "@/app/filieres/apprentissagesCritiques/modulesOfApprentissageCritique"
import Image from "next/image";
import { useI18n } from "@/lib/I18nProvider";


/**
 * Composant de la liste des apprentissages critiques
 * Affiche la liste des apprentissages critiques d'une compétence
 *
 * @param {number} idCompetence - Identifiant de la compétence
 * @returns {JSX.Element} Composant React
 */
export default function ListApprentissagesCritiques({idCompetence}:{idCompetence: number}) {
    const { t } = useI18n();
    const [apprentissagesCritiques, setApprentissagesCritiques] = useState<apprentissagesCritiquesStruct>({})
    const [apcAsModule, setApcAsModule] = useState<ModulesOfAPC>({})

    const [levels, setLevels] = useState<string[]>([])
    const [levelClicked, setLevelClicked] = useState<number>(-1)

    const [idApcClicked, setApcClicked] = useState<number>(-1)


    useEffect(() => {
        Promise.all([
            axios.get("/api/proxy/apc/niveaux", {withCredentials: true}),
            axios.get("/api/proxy/apc/apprentissages", {withCredentials: true}),
        ]).then(([niveauxRes, apprentissagesRes]) => {
            const niveauxRows: Array<{ id_niveau: number; id_competence: number; niveau: number }> =
                Array.isArray(niveauxRes.data) ? niveauxRes.data : []
            const apprentissagesRows: Array<{
                id_apprentissage_critique: number;
                id_niveau: number;
                libelle_apprentissage: string;
            }> = Array.isArray(apprentissagesRes.data) ? apprentissagesRes.data : []

            const niveauById = new Map<number, number>()
            for (const row of niveauxRows) {
                if (row.id_competence === idCompetence) {
                    niveauById.set(row.id_niveau, row.niveau)
                }
            }

            const grouped: apprentissagesCritiquesStruct = {}
            for (const row of apprentissagesRows) {
                const niveau = niveauById.get(row.id_niveau)
                if (niveau === undefined) continue
                if (!grouped[niveau]) grouped[niveau] = []
                grouped[niveau].push({
                    id_competence: idCompetence,
                    niveau,
                    id_apprentissage_critique: row.id_apprentissage_critique,
                    libelle_apprentissage: row.libelle_apprentissage,
                })
            }

            setApprentissagesCritiques(grouped)
            const dataLevels = Object.keys(grouped)
            setLevels(dataLevels)
            if (dataLevels.length > 0) {
                setLevelClicked(parseInt(dataLevels[0]))
            }
        })
    }, [idCompetence]);

    useEffect(() => {
        Promise.all([
            axios.get("/api/proxy/apc/ac_modules", {withCredentials: true}),
            axios.get("/api/proxy/apc/modules", {withCredentials: true}),
        ]).then(([acModulesRes, modulesRes]) => {
            const acModulesRows: Array<{ id_apprentissage_critique: number; id_module: number }> =
                Array.isArray(acModulesRes.data) ? acModulesRes.data : []
            const modulesRows: Array<{
                id_module: number;
                code_module: string;
                nom: string;
                id_responsable: number;
            }> = Array.isArray(modulesRes.data) ? modulesRes.data : []

            const moduleById = new Map(modulesRows.map((m) => [m.id_module, m]))
            const grouped: ModulesOfAPC = {}
            for (const link of acModulesRows) {
                const mod = moduleById.get(link.id_module)
                if (!mod) continue
                if (!grouped[link.id_apprentissage_critique]) {
                    grouped[link.id_apprentissage_critique] = []
                }
                grouped[link.id_apprentissage_critique].push({
                    id_apprentissage_critique: link.id_apprentissage_critique,
                    id_module: mod.id_module,
                    code_module: mod.code_module,
                    nom: mod.nom,
                    id_responsable: mod.id_responsable,
                })
            }
            setApcAsModule(grouped)
        })
    }, []);

    function showModules(idApc: number){

        if (idApcClicked == idApc){
            setApcClicked(-1)
        }else if(idApc in apcAsModule){
            setApcClicked(idApc)
        }
    }

    return(
        <div className={"w-2/4 px-1 flex flex-col gap-4"}>
            {/* Affichage des niveaux */}
            <div className={"flex flex-row justify-around"}>
                {levels.map((level: string) => (
                    <div id={level} key={level} className={`w-32 h-14 px-2 flex justify-center items-center rounded-lg text-white cursor-pointer
                            ${levelClicked.toString() === level ? 'bg-usmb-blue' : 'bg-usmb-cyan'}`}

                         onClick={() => setLevelClicked(parseInt(level))}
                    >
                        <p className={"font-semibold text-base/5"}>{t("programs.level", { level })}</p>
                    </div>
                ))}
            </div>

            <div className={"flex flex-col gap-4"}>
                {/* Affichage des APC*/}
                {(Object.keys(apprentissagesCritiques).length > 0 && levelClicked >= 0 && Object.keys(apcAsModule).length > 0) && (
                    apprentissagesCritiques[levelClicked].map((apc: apprentissageCritique) => (
                        <div key={apc.id_apprentissage_critique}>
                            <div id={apc.id_apprentissage_critique.toString()}
                                 className={`flex justify-between items-center p-2 shadow-md font-medium bg-white
                                 ${(apc.id_apprentissage_critique in apcAsModule) ?
                                     'cursor-pointer' : 'cursor-not-allowed'
                                 }
                                 ${idApcClicked === apc.id_apprentissage_critique ? 'rounded-t-lg' : 'rounded-lg'}
                                 `}

                                 onClick={() => {showModules(apc.id_apprentissage_critique)}}
                            >
                                <p className={"max-w-[90%]"}>{apc.libelle_apprentissage}</p>
                                {(apc.id_apprentissage_critique in apcAsModule) && (
                                    <>
                                        {idApcClicked > -1 && idApcClicked === apc.id_apprentissage_critique ? (
                                            <Image src={moins} alt={t("programs.collapse_modules")} width={24} className={"w-6 h-6"} />
                                        ) : (
                                            <Image src={plus} alt={t("programs.expand_modules")} width={24} className={"w-6 h-6"} />
                                        )}
                                    </>
                                )}

                            </div>
                            {
                                idApcClicked > -1 && idApcClicked === apc.id_apprentissage_critique && (
                                    <ModulesOfApprentissageCritique listModules={apcAsModule[idApcClicked]} />
                                )
                            }
                        </div>
                    ))
                )}
            </div>
        </div>
    )
}
