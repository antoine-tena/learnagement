"use client"

import React, {Suspense, useState} from "react";
import Link from "next/link";
import {useSearchParams} from "next/navigation";
import axios from "axios";

import AlertBox from "../indicators/alertBox";
import { useI18n } from "@/lib/I18nProvider";

const PASSWORD_MIN_LENGTH = 12

function ActivationForm() {
    const { t } = useI18n();
    /* Le lien d'activation porte le jeton ; le mot de passe part en clair sur HTTPS, l'API le hache */
    const token = useSearchParams().get('token') ?? ''
    const [pwd, setPwd] = useState('')
    const [confirmation, setConfirmation] = useState('')
    const [message, setMessage] = useState<string | undefined>(undefined)
    const [isActivated, setIsActivated] = useState(false)

    async function activate(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault()
        if (pwd.length < PASSWORD_MIN_LENGTH) {
            setMessage(t("auth.password_min_length", { min: PASSWORD_MIN_LENGTH }))
            return
        }
        if (pwd !== confirmation) {
            setMessage(t("activate.password_mismatch"))
            return
        }
        try {
            await axios.post('/api/proxy/account-activation/confirm', {token, password: pwd},
                {headers: {"Content-Type": "application/json"}})
            setIsActivated(true)
            setMessage(undefined)
        } catch {
            setMessage(t("activate.invalid_link"))
        }
    }

    if (!token) {
        return <p>{t("activate.missing_token")}</p>
    }
    if (isActivated) {
        return <AlertBox text={t("activate.success")} color={"bg-usmb-green"}/>
    }
    return (
        <>
            {message && <AlertBox text={message} color={"bg-usmb-red"}/>}
            <form className={"flex flex-col gap-2"} method='post' onSubmit={activate}>
                <label htmlFor="pwd">{t("activate.password_label")}</label>
                <input type="password" id="pwd" name="password" autoComplete="new-password" required={true}
                       minLength={PASSWORD_MIN_LENGTH} onChange={e => setPwd(e.target.value)}/>
                <label htmlFor="confirmation">{t("activate.confirmation_label")}</label>
                <input type="password" id="confirmation" name="confirmation" autoComplete="new-password"
                       required={true} onChange={e => setConfirmation(e.target.value)}/>
                <button type="submit">{t("auth.activate_account")}</button>
            </form>
        </>
    )
}

export default function ActivateAccount() {
    const { t } = useI18n();
    /* Page permettant d'activer son compte */
    return (
        <main className={"h-screen flex flex-col items-center justify-center"}>
            <div className={"flex flex-col items-center justify-around gap-4 p-4 shadow-lg"}>
                <Suspense>
                    <ActivationForm/>
                </Suspense>
                <Link href={"/connection"} className={"button-second"}>{t("actions.back")}</Link>
            </div>
        </main>
    );
}
