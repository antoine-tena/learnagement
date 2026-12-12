// Composant de connexion
// Gère l'authentification des utilisateurs
// Props: Aucune

"use client"

import React, {Suspense, useEffect, useState} from "react";
import {useRouter, useSearchParams} from "next/navigation"
import Image from "next/image";
import {signIn, useSession} from "next-auth/react"
import Link from "next/link";
import {z} from "zod"

import leftArrow from "@/public/left-arrow.png"
import { useI18n } from "@/lib/I18nProvider";
import { LanguageSwitcher } from "@/lib/LanguageSwitcher";

const MIN_PASSWORD_LENGTH = 4;



/**
 * Composant de connexion
 * Gère la page de connexion avec formulaire et gestion des erreurs
 *
 * @returns {JSX.Element} Composant React
 */
function ConnectionForm() {
    const { t } = useI18n();
    const {data: session, status} = useSession()
    const router = useRouter();
    const searchParams = useSearchParams();
    // L'URL porte l'erreur renvoyée par NextAuth après un échec de connexion
    const hasCredentialsError = searchParams.get('error') === 'CredentialsSignin'

    const [login, setLogin] = useState('')
    const [mdp, setMdp] = useState('')
    const [loginMsgError, setLoginMsgError] = useState<string | undefined>(undefined)
    const [mdpMsgError, setMdpMsgError] = useState<string | undefined>(undefined)

    const schema = z.object({
        email: z.string().email(t("auth.invalid_email")),
        password: z.string().min(MIN_PASSWORD_LENGTH, t("auth.password_min_length", { min: MIN_PASSWORD_LENGTH })),
    });

    // fonctions qui permettent d'afficher les messages d'erreurs en cas de mauvais remplissage des input
    // (handleValidation, handleLogin, handleMdp)
    function handleValidation(formData: object, schema: z.Schema, fieldName: string, setErrorMsg: (message: string | undefined) => void) {
        const result = schema.safeParse(formData)
        if (!result.success) {
            const formatted = result.error.format() as unknown as { [key: string]: { _errors: string[] } }
            console.log(formatted)

            setErrorMsg(formatted[fieldName]?._errors[0])
        }else{
            setErrorMsg(undefined)
        }
    }

    function handleLogin() {
        const formData = {
            email: login,
        };
        handleValidation(formData, schema, 'email', setLoginMsgError);
    }

    function handleMdp() {
        const formData = {
            password: mdp
        };
        handleValidation(formData, schema, 'password', setMdpMsgError);
    }

    useEffect(() => {
        if (status == 'authenticated'){
            router.push('/homepage')
        }

    }, [session, router, status]);


    const credentialsAction = (formData: FormData) => {
        const credentials = Object.fromEntries(formData.entries())
        const formDataForZod = {
            email: credentials.username,
            password: credentials.password
        }

        if(schema.safeParse(formDataForZod).success){
            signIn("credentials", credentials)
        }
    }

    return (
        <div className={"w-screen h-screen flex justify-center items-center"}>
            <form className={"flex flex-col items-center justify-center pt-4 p-3 shadow-lg"} action={credentialsAction}>
                <div className={"w-full flex items-center justify-between"}>
                    <Link href={"/"} aria-label={t("nav.back_home")}><Image src={leftArrow} alt={t("nav.back_home")} width={24} height={24} /></Link>
                    <LanguageSwitcher />
                </div>
                <div className={"flex flex-col px-9 pb-9 pt-5"}>
                    <div className={"mb-2"}>
                        <label htmlFor="credentials-username">{t("auth.login_label")}</label>
                        <input type="mail" id="credentials-username" name="username" required={true} value={login}
                               onChange={e => setLogin(e.target.value)} onBlur={handleLogin}/>
                        {loginMsgError != undefined && <p className={"text-usmb-red self-center text-xs"}>{loginMsgError}</p>}
                    </div>

                    <div className={"mb-7"}>
                        <label htmlFor="credentials-password">{t("auth.password_label")}</label>
                        <input type="password" id="credentials-password" name="password" required={true} value={mdp}
                               onChange={e => setMdp(e.target.value)} onBlur={handleMdp}/>
                        {mdpMsgError != undefined && <p className={"text-usmb-red self-center text-xs"}>{mdpMsgError}</p>}
                    </div>
                    {hasCredentialsError && <p className={"text-usmb-red self-center mb-7"}>{t("auth.invalid_credentials")}</p>}
                    <button type="submit" className={"self-center bg-usmb-cyan"}>{t("auth.submit")}</button>
                </div>
                <Link href={'/activateAccount'} className={"text-xs underline text-usmb-cyan cursor-pointer"}>{t("auth.activate_account")}</Link>
            </form>
        </div>

    )
}

export default function Page() {
    return (
        <Suspense>
            <ConnectionForm />
        </Suspense>
    )
}
