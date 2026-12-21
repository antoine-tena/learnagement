    const fetchUniversities = async () => {
        //const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/";

        let universities = [];
        try {
            /*const response = await fetch(url, {
                headers: {
                    "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
                    "Content-Type": "application/json"
                }
            });*/

            const response = await fetch("/api.php?path=university/");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            universities = await response.json();
            console.log("Universities: ", universities)
        } catch (error) {
            console.error(error.message);
        }

        return universities;
    }

    const fetchWishes = async () => {
        //const url = (window.ENV.BACKEND_URL + ':' + window.ENV.BACKEND_PORT) + "/university/etudiant/" + window.ENV.USER_ID + "/wishes";
        let wishes = [];
        try {
            /*const response = await fetch(url, {
                headers: {
                    "Authorization": `Bearer ${window.ENV.USER_TOKEN}`,
                    "Content-Type": "application/json"
                }

            });*/

            const response = await fetch("/api.php?path=university/etudiant/" + window.ENV.USER_ID + "/wishes/");
            if (!response.ok) {
                throw new Error(`Response status: ${response.status}`);
            }

            wishes = await response.json();
        } catch (error) {
            console.error(error.message);
        }

        return wishes;
    }

