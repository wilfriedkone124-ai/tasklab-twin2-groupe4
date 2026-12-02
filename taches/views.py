from django.db.models import Count
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import Tache
from .forms import TacheForm

def compter_par_statut():
    """Nombre de tâches par statut (toutes les tâches, filtre ignoré)."""
    comptes = dict(Tache.objects.values_list("statut").annotate(n=Count("id")))
    return [
        {"code": code, "libelle": libelle, "nombre": comptes.get(code, 0)}
        for code, libelle in Tache.STATUTS
    ]

def liste_taches(request):
    taches = Tache.objects.all().order_by("-date_creation")
    statut = request.GET.get("statut")
    if statut in dict(Tache.STATUTS):
        taches = taches.filter(statut=statut)
    else:
        statut = None  # absent ou invalide : pas de filtre
    return render(request, "taches/liste.html", {
        "taches": taches,
        "statut_actif": statut,
        "compteurs": compter_par_statut(),
        "total": Tache.objects.count(),
    })

def creer_tache(request):
    form = TacheForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tâche créée.")
        return redirect("liste_taches")
    return render(request, "taches/form.html", {"form": form, "titre": "Nouvelle tâche"})

def modifier_tache(request, pk):
    tache = get_object_or_404(Tache, pk=pk)
    form = TacheForm(request.POST or None, instance=tache)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tâche modifiée.")
        return redirect("liste_taches")
    return render(request, "taches/form.html", {"form": form, "titre": "Modifier la tâche"})

@require_POST
def supprimer_tache(request, pk):
    tache = get_object_or_404(Tache, pk=pk)
    tache.delete()
    messages.success(request, "Tâche supprimée.")
    return redirect("liste_taches")