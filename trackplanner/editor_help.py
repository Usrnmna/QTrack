"""English source strings and French translations for guided editor commands."""
from PySide6.QtCore import QLocale


_FRENCH = {
    "&Edit": "&Édition", "Undo": "Annuler", "Redo": "Rétablir",
    "Editor commands…": "Commandes de l’éditeur…", "Editor commands": "Commandes de l’éditeur",
    "Drag a catalog article onto the board. Hold Shift while dropping to bypass connector snapping.":
        "Faites glisser un article du catalogue sur le plateau. Maintenez Maj pendant le dépôt pour ignorer l’aimantation des raccords.",
    "Frame the board and all placed track.": "Cadrez le plateau et toutes les voies posées.",
    "Select directed sections to measure a route through a turnout.":
        "Sélectionnez les tronçons orientés pour mesurer un parcours à travers un aiguillage.",
    "Step back through edits and selections.": "Revenez sur les modifications et les sélections.",
    "Replay an undone step.": "Rétablissez l’étape annulée.",
    "Keep the current working layout in the local library.":
        "Conservez le plan de travail dans la bibliothèque locale.",
    "Pin straight-line": "Épingler la distance à vol d’oiseau",
    "Pin along track": "Épingler la longueur du parcours",
    "&Help": "&Aide", "&View": "&Affichage", "&File": "&Fichier",
    "Guided practice": "Exercices guidés",
    "Open exercise": "Ouvrir l’exercice",
    "Oval": "Ovale", "Station": "Gare", "Board with a siding": "Plateau avec voie de garage",
    "Fit to view": "Ajuster à la vue",
    "Measure track…": "Mesurer la voie…", "Measure track": "Mesurer la voie",
    "Choose a direction and add the first section.": "Choisissez un sens et ajoutez le premier tronçon.",
    "Add section": "Ajouter un tronçon", "Remove last": "Retirer le dernier",
    "Directed section": "Tronçon orienté", "Chosen route": "Parcours choisi",
    "Along track": "Le long de la voie", "Straight-line": "À vol d’oiseau",
    "Save to library": "Enregistrer dans la bibliothèque",
    "Close": "Fermer", "Units": "Unités", "Measurement units": "Unités de mesure",
    "Millimeters": "Millimètres", "Centimeters": "Centimètres", "Meters": "Mètres",
    "Inches": "Pouces", "Feet": "Pieds",
    "Measure one curve on the closed oval.": "Mesurez une courbe de l’ovale fermé.",
    "Measure the two straight sections beside the station platform.":
        "Mesurez les deux tronçons droits le long du quai.",
    "Follow the turnout’s diverging exit onto the siding.":
        "Suivez la sortie déviée de l’aiguillage vers la voie de garage.",
    "1. Choose {open}, then {fit}.": "1. Choisissez {open}, puis {fit}.",
    "2. Open {measure} in {view}. For each section below, select its number and direction, then choose {add}.":
        "2. Dans {view}, choisissez « {measure} ». Pour chaque tronçon ci-dessous, sélectionnez son numéro et son sens, puis choisissez {add}.",
    "3. Check {along} against {distance}. Choose {close}, then {save} to keep your own copy.":
        "3. Vérifiez que la valeur « {along} » est de {distance}. Choisissez {close}, puis {save} pour conserver votre copie.",
}


def editor_text(source):
    """Use the Qt display locale for practice help and its associated editor controls."""
    return _FRENCH.get(source, source) if QLocale().language() == QLocale.Language.French else source
