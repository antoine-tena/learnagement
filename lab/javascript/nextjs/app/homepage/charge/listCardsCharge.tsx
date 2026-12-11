import axios from "axios";
import {useEffect, useState} from "react";
import { ChargeState, ChargeType } from "@/app/types/charge/charges";
import {useSession} from "next-auth/react";
import CardCharge from "@/app/homepage/charge/cardCharge";
import Loader from "@/app/indicators/loading";
import SetCookie from "@/app/connection/setCookie";
import {User} from "next-auth";

export default function ListCardsCharge(){
    const {data: session} = useSession()
    const [charges, setCharges] = useState<ChargeState>({
        Charge: -1,
        CM: -1,
        TD: -1,
        TP: -1
    })
    const [isLoading, setIsLoading] = useState(true)

    const chargeTypes: ChargeType[] = ['CM', 'TD', 'TP'];
    const chargeTotCmTdTp = charges.CM + charges.TD + charges.TP

    useEffect(() => {
        if (session){
            axios.get(`/api/proxy/enseignants/${session.user.id}/charge`, {withCredentials: true})
                .then(response => {
                    if (response.status == 200){
                        const rows: Array<{ duree_h: number; type: string }> = Array.isArray(response.data) ? response.data : [];
                        const totals: ChargeState = { Charge: 0, CM: 0, TD: 0, TP: 0 };
                        for (const row of rows) {
                            const hours = Number(row.duree_h) || 0;
                            totals.Charge += hours;
                            if (row.type === 'CM' || row.type === 'TD' || row.type === 'TP') {
                                totals[row.type] += hours;
                            }
                        }
                        setCharges(totals)
                        setIsLoading(false)
                    }else{
                        console.log('erreur')
                    }
                })
        }

    }, [session]);


        if (isLoading){
            return <Loader />
        }else{
            return(
                <div className={"w-full flex flex-grow justify-evenly"}>
                    {charges.Charge == chargeTotCmTdTp ?
                        <CardCharge label={'TOTAL'} dataDonut={[charges.CM, charges.TD, charges.TP]}/>
                        :
                        <CardCharge label={'TOTAL'} dataDonut={[charges.CM, charges.TD, charges.TP, charges.Charge - chargeTotCmTdTp]}/>
                    }
                    {chargeTypes.map((type) => (
                        <CardCharge
                            key={type}
                            label={type}
                            dataDonut={[charges[type], charges.Charge - charges[type]]}
                        />
                    ))}
                </div>
            )
        }
}
