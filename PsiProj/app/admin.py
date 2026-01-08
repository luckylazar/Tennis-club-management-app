from datetime import timedelta, date, datetime

from django.contrib import admin, messages
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import path

from django import forms
from django.utils.html import format_html

from app.models import Termin, AdminPanel, Korisnik, Mec
#Lazar Jevtovic 85/2022

class BulkTerminForm(forms.Form):
    """
    Forma za unosenje vise termina odjednom.
    """
    start_date = forms.DateField(
        label="Od datuma",
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    end_date = forms.DateField(
        label="Do datuma",
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    start_hour = forms.IntegerField(label="Početni sat", min_value=0, max_value=23, initial=8)
    end_hour = forms.IntegerField(label="Krajnji sat", min_value=0, max_value=23, initial=23)

class AddLeagueResultForm(forms.Form):
    """
    Forma za unosenje rezultata lige.
    """
    korisnici = Korisnik.objects.filter(is_superuser=False, status_liga=True)
    igrac1 = forms.ChoiceField(choices=[(k.pk, f"{k.first_name} {k.last_name}") for k in korisnici])
    igrac2 = forms.ChoiceField(choices=[(k.pk, f"{k.first_name} {k.last_name}") for k in korisnici])
    pobednik = forms.ChoiceField(choices=[("igrac1", "igrac1"), ("igrac2", "igrac2")], initial="igrac1", widget=forms.RadioSelect)

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data["igrac1"] == cleaned_data["igrac2"]:
            raise forms.ValidationError("Igrac 1 i Igrac 2 ne mogu biti isti!")
        return cleaned_data


@admin.register(Termin)
class TerminAdmin(admin.ModelAdmin):
    """
    Dodavanje obrade Termin modela u panelu.
    Dodata funcionalnost da se unese vise termina odjednom.
    """
    list_display = ('datum', 'vreme', 'korisnik')
    change_list_template = "admin/termin_changelist.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('bulk_add/', self.admin_site.admin_view(self.bulk_add_view), name='bulk_add_termin'),
        ]
        return custom_urls + urls

    def bulk_add_view(self, request):
        today = date.today()
        today_hour = datetime.now().hour

        if request.method == 'POST':
            form = BulkTerminForm(request.POST)
            if form.is_valid():
                start_date = form.cleaned_data['start_date']
                end_date = form.cleaned_data['end_date']
                start_hour = form.cleaned_data['start_hour']
                end_hour = form.cleaned_data['end_hour']

                skipped = []
                current = start_date
                while current <= end_date:
                    for hour in range(start_hour, end_hour + 1):
                        if not Termin.objects.filter(datum=current, vreme=hour).exists() and (current>today or (current==today and hour>today_hour)):
                            Termin.objects.create(datum=current, vreme=hour)
                        else:
                            skipped.append(f"{current} {hour}:00")
                    current += timedelta(days=1)
                if(skipped):
                    self.message_user(request, f"Preskočeni termini jer već postoje ili su prosli: {', '.join(skipped)}")
                else:
                    self.message_user(request, "Termini uspešno dodati.")
                return redirect('..')
        else:
            form = BulkTerminForm()

        return render(request, 'admin/bulk_add_termin.html', {'form': form})


@admin.register(AdminPanel)
class AdminPanelAdmin(admin.ModelAdmin):
    """
    Dodavanje obrade AdminPanel modela u Django panel.
    Dodate metode za funkcionalnosti resetovanja lige, kreiranja turnira i dodavanja rezultata lige.
    """
    list_display = ('NazivTurnira', 'LigaAktivna', 'TurnirAktivan', 'akcije')
    change_list_template = "admin/admin_changelist.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('toggle-liga/<int:admin_id>/', self.admin_site.admin_view(self.toggle_liga)),
            path('reset-liga/<int:admin_id>/', self.admin_site.admin_view(self.reset_liga)),
            path('kreiraj-turnir/<int:admin_id>/', self.admin_site.admin_view(self.kreiraj_turnir)),
            path('add_league_result/', self.admin_site.admin_view(self.add_league_result), name='add_league_result'),
        ]
        return custom_urls + urls

    def add_league_result(self, request):

        if request.method == 'POST':
            form = AddLeagueResultForm(request.POST)
            if form.is_valid():
                igrac1_id = form.cleaned_data['igrac1']
                igrac2_id = form.cleaned_data['igrac2']
                pobednik = form.cleaned_data['pobednik']

                igrac1 = Korisnik.objects.get(pk=igrac1_id)
                igrac2 = Korisnik.objects.get(pk=igrac2_id)
                igrac1.mecevi+=1
                igrac2.mecevi+=1
                igrac1.mecevi_ikada+=1
                igrac2.mecevi_ikada+=1
                if pobednik == 'igrac1':
                    igrac1.pobede+=1
                    igrac1.pobede_ikada+=1
                    igrac2.porazi+=1
                    igrac2.porazi_ikada+=1
                elif pobednik == 'igrac2':
                    igrac2.pobede+=1
                    igrac2.pobede_ikada+=1
                    igrac1.porazi+=1
                    igrac1.porazi_ikada+=1
                igrac1.save()
                igrac2.save()

                return redirect('..')
        else:
            form = AddLeagueResultForm()

        return render(request, 'admin/add_league_result.html', {'form': form})

    def akcije(self, obj):
        return format_html(
            '<a class="button" href="toggle-liga/{}/">Aktiviraj Ligu</a>&nbsp;'
            '<a class="button" href="reset-liga/{}/">Reset Lige</a>&nbsp;'
            '<a class="button" href="kreiraj-turnir/{}/">Kreiraj Turnir</a>',
            obj.id, obj.id, obj.id
        )
    akcije.short_description = 'Akcije'
    akcije.allow_tags = True

    def toggle_liga(self, request, admin_id):
        admin_panel = get_object_or_404(AdminPanel, id=admin_id)
        admin_panel.toggle_liga()
        messages.success(request, f"Liga aktivnost promenjena na: {admin_panel.LigaAktivna}")
        return redirect(request.META.get('HTTP_REFERER'))

    def reset_liga(self, request, admin_id):
        admin_panel = get_object_or_404(AdminPanel, id=admin_id)
        admin_panel.reset_liga()
        messages.success(request, "Liga je resetovana, svi termini i statistike su obrisani.")
        return redirect(request.META.get('HTTP_REFERER'))

    def kreiraj_turnir(self, request, admin_id):
        admin_panel = get_object_or_404(AdminPanel, id=admin_id)

        admin_panel.kreiraj_turnir("Turnir 1")
        messages.success(request, "Turnir kreiran!")
        return redirect(request.META.get('HTTP_REFERER'))

@admin.register(Mec)
class MecAdmin(admin.ModelAdmin):
    """
    Dodavanje obrade Mec modela u panelu.
    """
    list_display = ('idM', 'pozicija', 'idK1', 'idK2', 'set11', 'set12', 'set21', 'set22', 'set31', 'set32')
    list_editable = ('set11', 'set12', 'set21', 'set22', 'set31', 'set32')
