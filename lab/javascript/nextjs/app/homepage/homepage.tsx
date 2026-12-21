// Composant de la homepage
// Affiche la page principale avec la charge de cours et les compétences
// Props: Aucune
// Composants importés:
// - ListCardsCharge: Composant pour afficher la charge de cours
// - ListFilieres: Composant pour afficher les filières
// - Loader: Composant d'indicateur de chargement

import axios from "axios";
import {useSession} from "next-auth/react";
import {useState, useEffect} from "react";
import {useRouter} from "next/navigation";

import ListCardsCharge from "@/app/homepage/charge/listCardsCharge";
import ListFilieres from "@/app/filieres/listFilieres"
import Loader from "@/app/indicators/loading";
import { useI18n } from "@/lib/I18nProvider";

/**
 * Composant de la homepage
 * Affiche la page principale avec la charge de cours et les compétences
 *
 * @returns {JSX.Element} Composant React
 */
export default function Homepage(){
    const { t } = useI18n()
    const {data: session, status} = useSession()
    const router = useRouter()

    const [filieres, setNomFilieres] = useState<Filiere[]>([])
    const [isLoading, setIsLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        if(status == 'unauthenticated'){
            router.push('/connection')
        }
    }, [session, router]);

    useEffect(() => {
        if (status !== 'authenticated') return

        axios.get(`/api/proxy/enseignant/${session.user.id}/filieres`)
            .then(response => setNomFilieres(response.data))
            .catch(err => {
                console.error('Erreur chargement filières :', err)
                setError(err.response?.status ? t("errors.http_status", { status: err.response.status }) : t("errors.network"))
            })
            .finally(() => setIsLoading(false))
    }, [status, session?.user?.id, t])

    return(
        <>
            {session && <h1>{t("homepage.greeting", { name: session.user.firstname ?? "" })}</h1>}
            <div className={"h-screen flex flex-col items-center justify-around"}>
                <div className={"w-full self-start"}>
                    <h3>{t("homepage.teaching_load")}</h3>
                    <ListCardsCharge />
                </div>
                <div className={"w-full self-start"}>
                    <h3>{t("homepage.skills_by_program")}</h3>
                    {isLoading ? (
                        <Loader />
                    ) : error ? (
                        <p role="alert">{t("homepage.programs_load_error", { error })}</p>
                    ) : (
                        <ListFilieres filieres={filieres} />
                    )}
                </div>
            </div>
        </>
    )
}
