from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from .forms import TacheForm
from .models import Tache


class TacheTests(TestCase):
    def setUp(self):
        self.tache = Tache.objects.create(
            titre="Écrire le rapport", statut="A_FAIRE", priorite=1
        )

    # -- Tests de départ (conservés) --
    def test_creation_modele(self):
        tache = Tache.objects.create(titre="Réviser Django")
        self.assertEqual(str(tache), "Réviser Django")

    def test_liste_accessible(self):
        response = self.client.get(reverse("liste_taches"))
        self.assertEqual(response.status_code, 200)

    # -- Demandés par le sujet --
    def test_creation_valide(self):
        self.assertEqual(Tache.objects.count(), 1)
        self.assertEqual(self.tache.statut, "A_FAIRE")

    def test_get_liste_affiche_la_tache(self):
        reponse = self.client.get(reverse("liste_taches"))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Écrire le rapport")

    def test_creation_via_post(self):
        reponse = self.client.post(
            reverse("creer_tache"),
            {
                "titre": "Nouvelle tâche",
                "description": "",
                "statut": "A_FAIRE",
                "priorite": 2,
            },
        )
        self.assertRedirects(reponse, reverse("liste_taches"))
        self.assertEqual(Tache.objects.count(), 2)

    def test_suppression_via_post(self):
        reponse = self.client.post(
            reverse("supprimer_tache", args=[self.tache.pk])
        )
        self.assertRedirects(reponse, reverse("liste_taches"))
        self.assertFalse(Tache.objects.filter(pk=self.tache.pk).exists())

    # -- Cas d'erreur --
    def test_suppression_en_get_refusee(self):
        reponse = self.client.get(
            reverse("supprimer_tache", args=[self.tache.pk])
        )
        self.assertEqual(reponse.status_code, 405)
        self.assertTrue(Tache.objects.filter(pk=self.tache.pk).exists())

    def test_titre_vide_refuse(self):
        reponse = self.client.post(
            reverse("creer_tache"),
            {"titre": "", "statut": "A_FAIRE", "priorite": 1},
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Tache.objects.count(), 1)

    def test_priorite_hors_limites_refusee(self):
        reponse = self.client.post(
            reverse("creer_tache"),
            {"titre": "Tâche absurde", "statut": "A_FAIRE", "priorite": 9},
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Tache.objects.count(), 1)

    def test_formulaire_valide(self):
        form = TacheForm(
            data={
                "titre": "Réviser",
                "description": "",
                "statut": "EN_COURS",
                "priorite": 3,
            }
        )
        self.assertTrue(form.is_valid())


class PrioriteValidationTests(TestCase):
    """Anomalie #7 : la priorité doit être validée dans le modèle."""

    def test_modele_refuse_priorite_hors_bornes(self):
        for valeur in (0, 4, 99):
            with self.assertRaises(ValidationError):
                Tache(titre="X", priorite=valeur).full_clean()

    def test_modele_accepte_priorite_valide(self):
        for valeur in (1, 2, 3):
            Tache(titre="X", priorite=valeur).full_clean()

    def test_admin_refuse_priorite_hors_bornes(self):
        User = get_user_model()
        User.objects.create_superuser("admin", "a@a.com", "pwd")
        self.client.login(username="admin", password="pwd")
        r = self.client.post(
            "/admin/taches/tache/add/",
            {"titre": "X", "statut": "A_FAIRE", "priorite": 5},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Tache.objects.count(), 0)
class FiltreStatutTests(TestCase):
    def setUp(self):
        Tache.objects.create(titre="A", statut="A_FAIRE")
        Tache.objects.create(titre="B", statut="EN_COURS")
        Tache.objects.create(titre="C", statut="EN_COURS")
        Tache.objects.create(titre="D", statut="TERMINEE")

    def test_filtre_statut_en_cours(self):
        r = self.client.get(reverse("liste_taches"), {"statut": "EN_COURS"})
        self.assertEqual({t.titre for t in r.context["taches"]}, {"B", "C"})

    def test_statut_invalide_ignore(self):
        r = self.client.get(reverse("liste_taches"), {"statut": "XYZ"})
        self.assertEqual(len(r.context["taches"]), 4)

class CompteurStatutTests(TestCase):
    def setUp(self):
        Tache.objects.create(titre="A", statut="A_FAIRE")
        Tache.objects.create(titre="B", statut="EN_COURS")
        Tache.objects.create(titre="C", statut="EN_COURS")
        Tache.objects.create(titre="D", statut="TERMINEE")

    def test_compteurs_par_statut(self):
        r = self.client.get(reverse("liste_taches"))
        n = {c["code"]: c["nombre"] for c in r.context["compteurs"]}
        self.assertEqual(n, {"A_FAIRE": 1, "EN_COURS": 2, "TERMINEE": 1})

    def test_compteurs_independants_du_filtre(self):
        r = self.client.get(reverse("liste_taches"), {"statut": "TERMINEE"})
        n = {c["code"]: c["nombre"] for c in r.context["compteurs"]}
        self.assertEqual(n["EN_COURS"], 2)

    def test_compteur_zero_si_aucune_tache(self):
        Tache.objects.all().delete()
        r = self.client.get(reverse("liste_taches"))
        self.assertTrue(all(c["nombre"] == 0 for c in r.context["compteurs"]))        