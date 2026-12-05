"""Générateur d'excuses : combine des morceaux de phrases selon la situation et le niveau."""

import random

SITUATIONS = {
    "retard": "Retard en cours",
    "rendu": "Rendu oublié",
    "absence": "Absence à un partiel",
    "anniversaire": "Anniversaire oublié",
    "reunion": "Réunion de projet ratée",
}

LEVELS = {
    "plausible": "Plausible",
    "douteux": "Douteux",
    "absurde": "Totalement absurde",
}

OPENINGS = {
    "retard": "Je suis vraiment désolé(e) pour mon retard :",
    "rendu": "Je n'ai malheureusement pas pu rendre mon travail à temps :",
    "absence": "Je n'ai pas pu être présent(e) au partiel :",
    "anniversaire": "Pardon d'avoir oublié ton anniversaire :",
    "reunion": "Je n'ai pas pu assister à la réunion de projet :",
}

CAUSES = {
    "plausible": [
        "mon train a été supprimé sans préavis",
        "mon réveil n'a pas sonné après une mise à jour du téléphone",
        "une coupure de courant a touché tout mon immeuble",
        "mon ordinateur a lancé une mise à jour de Windows de deux heures",
        "j'ai dû accompagner un proche aux urgences",
    ],
    "douteux": [
        "mon chat s'est enfermé dans la salle de bain avec mes clés",
        "un livreur a bloqué ma porte avec un colis de 40 kg",
        "mon voisin a décidé de repeindre la cage d'escalier à 7 h",
        "j'ai été pris(e) dans une manifestation de retraités à vélo",
        "mon frigo a fui et inondé mes notes de cours",
    ],
    "absurde": [
        "un pigeon a volé ma carte étudiante et je l'ai poursuivi jusqu'à Roubaix",
        "j'ai été recruté(e) en urgence comme figurant dans un film coréen",
        "mon ordinateur a développé une conscience et refuse de travailler le lundi",
        "une chèvre s'est installée sur le capot de ma voiture et refusait de partir",
        "j'ai accidentellement rejoint une secte de joueurs de pétanque",
    ],
}

COMPLICATIONS = {
    "plausible": [
        "et mon téléphone était à 1 % de batterie",
        "et je n'avais aucun moyen de prévenir",
        "et le bus de remplacement est arrivé une heure plus tard",
    ],
    "douteux": [
        "puis j'ai dû remplir un constat à l'amiable avec un trottinettiste",
        "et le serrurier ne prenait que les paiements en liquide",
        "et personne ne voulait croire mon histoire",
    ],
    "absurde": [
        "puis un drone m'a confondu(e) avec un colis Amazon",
        "et le Wi-Fi a été coupé par une tempête solaire très localisée",
        "et mon horoscope m'interdisait formellement de sortir",
    ],
}

CLOSINGS = {
    "retard": "Je ferai en sorte que cela ne se reproduise pas.",
    "rendu": "Je peux vous l'envoyer d'ici ce soir si vous l'acceptez.",
    "absence": "Je reste disponible pour une session de rattrapage.",
    "anniversaire": "Je t'invite au restaurant pour me rattraper.",
    "reunion": "Je rattrape le compte rendu et je m'occupe de la prochaine tâche.",
}


def generate_excuse(situation: str, level: str, rng: random.Random | None = None) -> str:
    """Retourne une excuse complète pour une situation et un niveau donnés."""
    if situation not in SITUATIONS:
        raise ValueError(f"Situation inconnue : {situation}")
    if level not in LEVELS:
        raise ValueError(f"Niveau inconnu : {level}")

    rng = rng or random.Random()
    cause = rng.choice(CAUSES[level])
    complication = rng.choice(COMPLICATIONS[level])
    return f"{OPENINGS[situation]} {cause}, {complication}. {CLOSINGS[situation]}"
