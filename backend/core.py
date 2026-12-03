"""Logique métier : validation, génération et stockage JSON."""
import hashlib, hmac, json, os, secrets, string
from pathlib import Path

SPECIAUX = "!@#$%^&*"
ITERATIONS = 600_000
FICHIER = Path(__file__).resolve().parent.parent / "mots_de_passe.json"

# ---------- Validation ----------
def valider_mot_de_passe(mdp: str) -> list[str]:
    """Retourne la liste des critères NON respectés (vide = valide)."""
    erreurs = []
    if len(mdp) < 12:
        erreurs.append(f"Au moins 12 caractères (actuellement {len(mdp)})")
    if not any(c.isupper() for c in mdp):
        erreurs.append("Au moins une lettre majuscule")
    if not any(c.islower() for c in mdp):
        erreurs.append("Au moins une lettre minuscule")
    if not any(c.isdigit() for c in mdp):
        erreurs.append("Au moins un chiffre")
    if not any(c in SPECIAUX for c in mdp):
        erreurs.append("Au moins un caractère spécial parmi ! @ # $ % ^ & *")
    return erreurs

# ---------- Génération ----------
def generer_mot_de_passe(longueur=16, majuscules=True, minuscules=True,
                         chiffres=True, speciaux=True) -> str:
    if not 12 <= longueur <= 128:
        raise ValueError("La longueur doit être comprise entre 12 et 128.")
    groupes = [g for g, actif in (
        (string.ascii_uppercase, majuscules), (string.ascii_lowercase, minuscules),
        (string.digits, chiffres), (SPECIAUX, speciaux)) if actif]
    if not groupes:
        raise ValueError("Sélectionnez au moins une catégorie.")
    # Un caractère garanti par catégorie, puis le reste au hasard.
    caracteres = [secrets.choice(g) for g in groupes]
    alphabet = "".join(groupes)
    caracteres += [secrets.choice(alphabet) for _ in range(longueur - len(caracteres))]
    # Mélange sécurisé (Fisher-Yates avec secrets)
    for i in range(len(caracteres) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        caracteres[i], caracteres[j] = caracteres[j], caracteres[i]
    return "".join(caracteres)

# ---------- Hachage ----------
def hacher(mdp: str, sel: bytes | None = None) -> tuple[str, str]:
    sel = sel or secrets.token_bytes(16)
    empreinte = hashlib.pbkdf2_hmac("sha256", mdp.encode(), sel, ITERATIONS)
    return sel.hex(), empreinte.hex()

def correspond(mdp: str, sel_hex: str, empreinte_hex: str, iterations=ITERATIONS) -> bool:
    calc = hashlib.pbkdf2_hmac("sha256", mdp.encode(), bytes.fromhex(sel_hex), iterations)
    return hmac.compare_digest(calc.hex(), empreinte_hex)

# ---------- Lecture / écriture ----------
def lire_donnees() -> list[dict]:
    if not FICHIER.exists():
        return []
    with FICHIER.open(encoding="utf-8") as f:
        return json.load(f)

def ecrire_donnees(donnees: list[dict]) -> None:
    tmp = FICHIER.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=2)
    os.replace(tmp, FICHIER)

def deja_present(mdp: str, donnees: list[dict], compte: str) -> bool:
    """Évite les doublons sur un autre compte, y compris les anciens hachages."""
    return any(
        e.get("compte") != compte and (
            e.get("mot_de_passe") == mdp or
            ("sel" in e and "empreinte" in e and
             correspond(mdp, e["sel"], e["empreinte"],
                        e.get("iterations", ITERATIONS)))
        )
        for e in donnees
    )

def enregistrer(compte: str, mdp: str) -> dict:
    compte = compte.strip()
    if not compte:
        return {"ok": False, "erreurs": ["Indiquez le compte ou service."]}
    erreurs = valider_mot_de_passe(mdp)
    if erreurs:
        return {"ok": False, "erreurs": erreurs}
    donnees = lire_donnees()
    if deja_present(mdp, donnees, compte):
        return {"ok": False, "erreurs": ["Ce mot de passe est déjà enregistré pour un autre compte."]}
    sel, empreinte = hacher(mdp)
    entree = {
        "compte": compte,
        "sel": sel,
        "empreinte": empreinte,
        "iterations": ITERATIONS,
    }
    index = next((i for i, e in enumerate(donnees) if e.get("compte") == compte), None)
    if index is None:
        donnees.append(entree)
    else:
        donnees = [e for i, e in enumerate(donnees)
                   if e.get("compte") != compte or i == index]
        donnees[index] = entree
    ecrire_donnees(donnees)
    return {"ok": True}

def lister_comptes() -> list[dict]:
    return [{"compte": e["compte"]} for e in lire_donnees()]
