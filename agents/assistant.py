"""L'assistant : retrouve les passages pertinents, puis fait rédiger la réponse.

La règle qui compte est dans le prompt système : le modèle répond à partir des
passages fournis, et dit qu'il ne sait pas quand ils ne suffisent pas. C'est ce
qui sépare un assistant de cours d'un modèle qui invente une réponse plausible.
"""
import http.client
import json
import os

import anthropic

from memory import vector_store

MODELE = "claude-opus-5"

SYSTEME = """Tu es un assistant qui aide un étudiant à réviser ses cours.

Tu réponds UNIQUEMENT à partir des extraits de cours fournis dans le message.
Si les extraits ne contiennent pas la réponse, dis-le franchement : « Ce n'est
pas dans les cours que tu m'as donnés. » N'invente jamais une définition ni un
exemple qui ne s'y trouve pas.

Réponds en français, de façon directe et pédagogique. Cite la source entre
parenthèses quand tu t'appuies sur un extrait précis."""


def construire_message(question, passages):
    extraits = "\n\n".join(
        f"--- extrait {i} (source : {p['source']}) ---\n{p['texte']}"
        for i, p in enumerate(passages, 1)
    )
    return f"Extraits de cours :\n\n{extraits}\n\nQuestion de l'étudiant : {question}"


def repondre(question, n=4):
    """-> (réponse, passages utilisés).

    Si le fournisseur choisi est indisponible, renvoie les passages seuls.
    """
    passages = vector_store.chercher(question, n=n)
    if not passages:
        return ("Aucun cours n'est indexé. Lance d'abord : python ingest.py <dossier>",
                [])

    fournisseur = os.getenv("BOTAI_FOURNISSEUR", "anthropic").strip().lower()
    rediger = {"anthropic": _anthropic, "ollama": _ollama}.get(fournisseur)
    if rediger is None:
        return _sans_modele(passages, "fournisseur inconnu"), passages
    return rediger(construire_message(question, passages), passages), passages


def _anthropic(message, passages):
    try:
        client = anthropic.Anthropic()
        reponse = client.messages.create(
            model=MODELE,
            max_tokens=4096,
            system=SYSTEME,
            messages=[{"role": "user", "content": message}],
        )
        texte = "".join(b.text for b in reponse.content if b.type == "text")
        return texte
    except TypeError:
        # le SDK ne lève pas AuthenticationError quand *aucun* identifiant n'est
        # résolvable : il échoue en construisant les en-têtes de la requête
        return _sans_modele(passages, "aucun identifiant Anthropic trouvé")
    except anthropic.AuthenticationError:
        return _sans_modele(passages, "aucun identifiant Anthropic trouvé")
    except anthropic.APIConnectionError:
        return _sans_modele(passages, "pas de connexion à l'API")
    except anthropic.RateLimitError:
        return _sans_modele(passages, "quota dépassé")
    except anthropic.APIStatusError as e:
        return _sans_modele(passages, f"erreur API {e.status_code}")


def _ollama(message, passages):
    modele = os.getenv("BOTAI_MODELE_OLLAMA", "llama3.2:1b").strip()
    if not modele or modele.lower().endswith((":cloud", "-cloud")):
        return _sans_modele(passages, "choisis un modèle Ollama local")

    corps = json.dumps({
        "model": modele,
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEME},
            {"role": "user", "content": message},
        ],
    }).encode("utf-8")

    # Connexion directe : ni proxy HTTP ni redirection des extraits de cours.
    connexion = http.client.HTTPConnection("127.0.0.1", 11434, timeout=120)
    try:
        connexion.request("POST", "/api/chat", body=corps,
                          headers={"Content-Type": "application/json"})
        reponse = connexion.getresponse()
        if reponse.status == 404:
            return _sans_modele(passages, "modèle introuvable, vérifie ollama list")
        if reponse.status != 200:
            return _sans_modele(passages, f"erreur Ollama {reponse.status}")
        texte = json.loads(reponse.read())["message"]["content"]
        if isinstance(texte, str) and texte.strip():
            return texte
    except (OSError, http.client.HTTPException):
        return _sans_modele(passages, "Ollama indisponible, vérifie ollama serve")
    except (ValueError, KeyError, TypeError):
        pass
    finally:
        connexion.close()
    return _sans_modele(passages, "réponse Ollama invalide")


def _sans_modele(passages, raison):
    lignes = [f"[mode recherche seule — {raison}]",
              "Voici les passages les plus proches de ta question :", ""]
    for i, p in enumerate(passages, 1):
        lignes.append(f"{i}. ({p['source']}) {p['texte'][:300]}...")
    return "\n".join(lignes)
