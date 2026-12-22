"""Les mots dont sont faites les données fictives : aucun ne désigne une personne réelle."""

from dataclasses import dataclass
from enum import StrEnum

FIRST_NAMES = (
    "Adèle", "Alix", "Amandine", "Antonin", "Armand", "Aurore", "Basile", "Bastien", "Bérénice",
    "Camille", "Capucine", "Célestin", "Clément", "Colette", "Constance", "Corentin", "Daphné",
    "Désiré", "Edgar", "Éloïse", "Émile", "Ernest", "Faustine", "Félicie", "Firmin", "Gaspard",
    "Gustave", "Hector", "Héloïse", "Honorine", "Ignace", "Isaure", "Jeanne", "Joachim", "Josèphe",
    "Léandre", "Léonie", "Lucien", "Lucille", "Mahaut", "Marcel", "Margaux", "Maxence", "Mélisande",
    "Noé", "Octave", "Odile", "Olympe", "Philémon", "Prosper", "Rosalie", "Sacha", "Salomé",
    "Séraphin", "Solène", "Théodore", "Tiphaine", "Ulysse", "Valentin", "Zélie",
)  # fmt: skip

LAST_NAMES = (
    "Aubépine", "Balsamine", "Bergamote", "Bourrache", "Bruyère", "Campanule", "Capucin",
    "Cardamome", "Cerfeuil", "Chicorée", "Ciboulette", "Coquelicot", "Coriandre", "Cyprès",
    "Dahlia", "Églantier", "Épicéa", "Fenouil", "Fougère", "Framboisier", "Frêne", "Gentiane",
    "Genêt", "Glycine", "Groseillier", "Hellébore", "Houx", "Jacinthe", "Jonquille", "Lavande",
    "Liseron", "Mélèze", "Mélisse", "Mimosa", "Muguet", "Myrtille", "Noisetier", "Œillet",
    "Orpin", "Pâquerette", "Pervenche", "Pissenlit", "Pivoine", "Primevère", "Prunellier",
    "Renoncule", "Romarin", "Roseau", "Sarriette", "Saule", "Serpolet", "Sorbier", "Sureau",
    "Tamaris", "Tilleul", "Trèfle", "Tulipe", "Verveine", "Violette", "Viorne",
)  # fmt: skip

COMPANIES = (
    "Alpes Logiciels", "Atelier Névé", "Bureau Cairn", "Capteurs du Lac", "Cimes Industrie",
    "Combe Énergie", "Crêtes Data", "Fruitière Numérique", "Glacier Systèmes", "Lauze Bâtiment",
    "Moraine Mécanique", "Pierrier Robotique", "Sérac Conseil", "Torrent Automatismes",
    "Vallon Matériaux",
)  # fmt: skip


@dataclass(frozen=True)
class City:
    """Une ville de stage ; sans coordonnées, la carte la compte à part."""

    name: str
    postcode: str
    country: str = "France"
    # Latitude et longitude du centre de la ville.
    coordinates: tuple[float, float] | None = None


CITIES = (
    City("Annecy", "74000", coordinates=(45.8992, 6.1294)),
    City("Chambéry", "73000", coordinates=(45.5646, 5.9178)),
    City("Grenoble", "38000", coordinates=(45.1885, 5.7245)),
    City("Lyon", "69003", coordinates=(45.764, 4.8357)),
    City("Genève", "1201", "Suisse", (46.2044, 6.1432)),
    City("Albertville", "73200", coordinates=(45.6755, 6.3925)),
    City("Aix-les-Bains", "73100", coordinates=(45.6886, 5.9153)),
    City("Thonon", "74200", coordinates=(46.3706, 6.4797)),
    City("Faverges", "74210"),
)

INTERNSHIP_TITLES = (
    "Tableau de bord de production", "Jumeau numérique d'une ligne", "Capteurs sans fil",
    "Bilan carbone d'un site", "Refonte d'une application web", "Maintenance prédictive",
    "Isolation d'un bâtiment ancien", "Pilotage d'un robot", "Analyse de données qualité",
    "Simulation thermique",
)  # fmt: skip

FAKE_MAIL_DOMAIN = "example.org"
COMPONENT = "Polytech"


class InternshipNature(StrEnum):
    """Les natures de stage du jeu fictif."""

    ASSISTANT_ENGINEER = "assistant ingénieur"
    END_OF_STUDIES = "fin d'études"
