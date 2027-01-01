"""Vérifie le choix du modèle sans serveur, sans clé et sans indexer de cours."""
import json
import os
import unittest
from unittest.mock import patch

from agents import assistant


class ChoixDuModele(unittest.TestCase):
    def setUp(self):
        self.passages = [{"source": "cours.md", "texte": "Une arête relie deux sommets."}]
        self.enterContext(patch.dict(os.environ, {"BOTAI_FOURNISSEUR": "ollama"}, clear=True))
        self.recherche = self.enterContext(
            patch.object(assistant.vector_store, "chercher", return_value=self.passages)
        )
        self.anthropic = self.enterContext(patch("anthropic.Anthropic"))
        self.http = self.enterContext(patch("http.client.HTTPConnection"))
        self.connexion = self.http.return_value
        self.reponse = self.connexion.getresponse.return_value
        self.reponse.status = 200

    def test_ollama_recoit_les_memes_extraits_et_la_consigne(self):
        os.environ["BOTAI_MODELE_OLLAMA"] = "mon-modele"
        self.reponse.read.return_value = b'{"message":{"content":"cours.md"}}'
        question = "Définis une arête."
        self.assertEqual(assistant.repondre(question), ("cours.md", self.passages))
        self.anthropic.assert_not_called()
        self.http.assert_called_once_with("127.0.0.1", 11434, timeout=120)
        self.connexion.request.assert_called_once()
        appel = self.connexion.request.call_args
        self.assertEqual(appel.args[:2], ("POST", "/api/chat"))
        self.assertEqual(json.loads(appel.kwargs["body"]), {
            "model": "mon-modele",
            "stream": False,
            "messages": [
                {"role": "system", "content": assistant.SYSTEME},
                {"role": "user", "content": assistant.construire_message(question, self.passages)},
            ],
        })
        self.connexion.close.assert_called_once()

    def test_panne_locale_sans_bascule_distante(self):
        for statut, corps in [(404, b""), (200, b"?"), (200, b'{"message":{"content":""}}')]:
            with self.subTest(statut=statut, corps=corps):
                self.reponse.status = statut
                self.reponse.read.return_value = corps
                texte, sources = assistant.repondre("Question")
                self.assertIn("recherche seule", texte)
                self.assertIn("cours.md", texte)
                self.assertEqual(sources, self.passages)
        self.connexion.request.side_effect = TimeoutError
        self.assertIn("recherche seule", assistant.repondre("Question")[0])
        self.anthropic.assert_not_called()

    def test_modele_vide_ou_cloud_sans_appel(self):
        for modele in (" ", "exemple:cloud", "exemple:1b-cloud"):
            os.environ["BOTAI_MODELE_OLLAMA"] = modele
            self.assertIn("recherche seule", assistant.repondre("Question")[0])
        self.anthropic.assert_not_called()
        self.http.assert_not_called()

    def test_fournisseur_inconnu_ne_transmet_rien(self):
        os.environ["BOTAI_FOURNISSEUR"] = "olama"
        self.assertIn("recherche seule", assistant.repondre("Question")[0])
        self.anthropic.assert_not_called()
        self.http.assert_not_called()

    def test_sans_passage_aucun_appel(self):
        self.recherche.return_value = []
        self.assertEqual(assistant.repondre("Question")[1], [])
        self.anthropic.assert_not_called()
        self.http.assert_not_called()

    def test_anthropic_par_defaut_conserve_la_reponse_et_les_sources(self):
        del os.environ["BOTAI_FOURNISSEUR"]
        appel = self.anthropic.return_value.messages.create
        appel.return_value.content = [unittest.mock.Mock(type="text", text="Réponse")]
        self.assertEqual(assistant.repondre("Question"), ("Réponse", self.passages))
        self.assertEqual(appel.call_args.kwargs["system"], assistant.SYSTEME)
        self.http.assert_not_called()

    def test_anthropic_par_defaut_sans_identifiants(self):
        del os.environ["BOTAI_FOURNISSEUR"]
        self.anthropic.side_effect = TypeError
        self.assertIn("aucun identifiant Anthropic", assistant.repondre("Question")[0])
        self.http.assert_not_called()
