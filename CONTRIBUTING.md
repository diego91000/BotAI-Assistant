# Contribuer à BotAI-Assistant

Merci de t'intéresser au projet ! BotAI-Assistant est un assistant de révision qui répond à partir de tes propres cours. Il est pensé pour les étudiants, et les contributions d'étudiants sont les bienvenues, même petites.

## Par où commencer

- Regarde les [issues ouvertes](https://github.com/diego91000/BotAI-Assistant/issues), en particulier celles marquées `good first issue`.
- Si tu veux travailler sur une issue, laisse un commentaire dessus pour éviter que deux personnes fassent la même chose.
- Pour une idée qui n'a pas encore d'issue, ouvre-en une d'abord : on en discute avant que tu y passes du temps.

## Installer le projet

Le projet utilise Python 3.11 (voir `.python-version`).

```bash
git clone https://github.com/diego91000/BotAI-Assistant.git
cd BotAI-Assistant
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Pour tester sans clé d'API, lance simplement les scripts : sans identifiants, `ask.py` bascule en mode recherche seule et affiche les passages retrouvés.

```bash
python ingest.py mes_cours/
python ask.py "c'est quoi un graphe biparti ?"
```

Pour la génération de réponses, voir la section Installation du README (`ant auth login` ou `ANTHROPIC_API_KEY`). Ne commite jamais de clé : le fichier `.env` est ignoré par Git, utilise `.env.example` comme modèle.

## Proposer une modification

1. Forke le dépôt et crée une branche à partir de `main` (`git checkout -b ma-modif`).
2. Fais des commits courts, avec un message qui dit ce que fait le commit (par exemple « Ajouter le reranking des passages »).
3. Vérifie que `ingest.py` et `ask.py` fonctionnent toujours sur un petit dossier de cours.
4. Ouvre une pull request vers `main` en expliquant ce que tu as changé et pourquoi. Relie-la à l'issue concernée (`Closes #12`).

## Conventions

- Le code, les commentaires et la documentation sont en français, comme le reste du projet.
- Garde le flux linéaire et lisible : le but du projet est de comprendre ce que fait chaque étape d'un RAG, pas de la cacher derrière un framework.
- Une décision de conception non évidente mérite une ligne de commentaire ou un mot dans la pull request.

## Signaler un bug

Ouvre une issue avec : ce que tu as lancé, ce que tu attendais, ce qui s'est passé (message d'erreur complet), ton système et ta version de Python.

## Licence

En contribuant, tu acceptes que ta contribution soit publiée sous la [licence MIT](LICENSE) du projet.
