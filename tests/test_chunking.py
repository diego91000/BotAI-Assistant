"""Tests du découpage, sans base vectorielle ni modèle à charger."""

import pytest

from memory.chunking import CHEVAUCHEMENT, TAILLE, decouper


@pytest.mark.parametrize("texte", ["", "  \n\t\n"])
def test_texte_vide(texte):
    assert decouper(texte) == []


def test_texte_court_reste_entier():
    texte = "Un graphe biparti.\n\nDeux ensembles de sommets."
    assert decouper(texte) == [texte]


def test_chevauchement_sans_separateur():
    # Trois zones distinctes rendent un décalage d'un caractère visible.
    debut = "a" * (TAILLE - CHEVAUCHEMENT)
    commun = "b" * CHEVAUCHEMENT
    suite = "c" * 20
    assert decouper(debut + commun + suite) == [debut + commun, commun + suite]


def test_fin_de_paragraphe_prioritaire_sur_les_espaces_suivants():
    premier = "Les graphes orientés"
    second = "Un arc relie deux sommets."
    texte = premier + "\n\n" + second
    assert decouper(texte, taille=36, chevauchement=0) == [premier, second]
