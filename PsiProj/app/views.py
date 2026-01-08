import calendar
from datetime import datetime, date, timedelta

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, PasswordResetForm
from django.shortcuts import render, redirect
from django.contrib import messages

from app.forms import RegisterForm
from app.models import Korisnik, AdminPanel, Termin, Turnir, Mec

from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.core.mail import send_mail
from django.shortcuts import render
from django.conf import settings
#Lazar Jevtovic 85/2022
def index(request):
    """
    Prikazuje pocetnu stranicu websajta.
    """
    return render(request, 'index.html')

def loginView(request):
    """
    Prikazuje stranicu za login.
    """
    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('index')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def registerView(request):
    """
    Prikazuje stranicu za registraciju.
    """
    form = RegisterForm()
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
        else:
            print(form.non_field_errors)
    return render(request, 'register.html', {'form': form})

@login_required(login_url='login')
def logoutView(request):
    """
    Poziva logout korisnika i preusmerava korisnika na pocetnu stranicu.
    """
    logout(request)
    return redirect('index')

def league(request):
    """
    Prikazuje stranicu za ligu, sa svim igracima.
    Obradjuje prijavu korisnika za ligu.
    """
    if(request.method == "POST"):
        panel = AdminPanel.objects.first()
        if request.user.is_superuser:
            messages.error(request, 'Admin ne moze da se prijavi za ligu.')
        elif(panel.LigaAktivna == False):
            messages.error(request, 'Liga nije aktivna')
            # msg = 'Liga nije aktivna'
        else:
            korisnik = request.user
            if(korisnik.status_liga == True):
                messages.error(request, 'Korisnik je vec prijavljen u ligu.')
                # msg = 'Korisnik je vec prijavljen u ligu.'
            else:
                korisnik.status_liga = True
                korisnik.save()
                messages.success(request, 'Uspešno ste prijavljeni za ligu!')
                return redirect('league')
    # else:
    #     msg = ''
    igraci = Korisnik.objects.filter(status_liga = True).order_by('-pobede')

    return render(request, 'league.html', {'igraci': igraci})

def player_statistics(request, id):
    """
    Prikazuje stranicu za statistiku pojedinacnog korisnika.
    """
    korisnik = Korisnik.objects.get(pk=id)
    return render(request, 'player_statistics.html', {'korisnik': korisnik})


def tournament(request):
    """
    Prikazuje stranicu za turnir sa kosturom.
    Obradjuje prijavu na turnir.
    """
    panel = AdminPanel.objects.first()

    if request.method == "POST":
        if request.user.is_superuser:
            messages.error(request, 'Admin ne moze da se prijavi za turnir.')
            return redirect('tournament')
        if not panel.TurnirAktivan:
            messages.error(request, 'Prijave za turnir nisu otvorene')
            return redirect('tournament')

        prijave = Turnir.objects.all()
        if len(prijave) == 16:
            messages.error(request, 'Sva mesta su popunjena!')
            return redirect('tournament')

        if prijave.filter(korisnik=request.user).exists():
            messages.error(request, "Vec ste prijavljeni na turnir.")
            return redirect('tournament')

        Turnir.objects.create(korisnik=request.user, pozicija=len(prijave) + 1)

        mec = Mec.objects.filter(pozicija=(len(prijave) + 2) // 2)
        if len(prijave) % 2 == 0:
            mec.update(idK1=request.user)
        else:
            mec.update(idK2=request.user)

        messages.success(request, 'Uspešno ste prijavljeni na turnir!')
        return redirect('tournament')

    mecevi = Mec.objects.all()
    context = {'mecevi': mecevi, 'naziv': panel.NazivTurnira, 'aktivan': panel.TurnirAktivan, 'brojUcesnika': len(Turnir.objects.all())}
    return render(request, 'tournament.html', context)

@login_required(login_url="/login/")
def reservations(request):
    """
    Prikazuje stranicu za rezervacije sa kalendarom.
    Obradjuje pregled termina po danima, rezervisanje termina, otkazivanje rezervacija termina.
    """
    today = date.today()
    month = int(request.POST.get('month', today.month))
    year = int(request.POST.get('year', today.year))

    if request.method == 'POST':
        if 'prev' in request.POST:
            month -= 1
            if month < 1:
                month = 12
                year -= 1
        elif 'next' in request.POST:
            month += 1
            if month > 12:
                month = 1
                year += 1

    first_day_of_month = date(year, month, 1)

    start_day = first_day_of_month - timedelta(days=first_day_of_month.weekday() if first_day_of_month.weekday()!=0 else 0)

    days = []
    for i in range(42):
        current_date = start_day + timedelta(days=i)
        has_reservation = Termin.objects.filter(korisnik=request.user, datum=current_date).exists()
        has_slots = Termin.objects.filter(datum=current_date).exists() and current_date>=today
        days.append({
            'date': current_date,
            'is_current_month': current_date.month == month,
            'is_today': current_date == today,
            'has_reservation': has_reservation,
            'has_slots': has_slots,
        })

    selected_day_str = request.GET.get('day')
    if selected_day_str:
        selected_day = date.fromisoformat(selected_day_str)
    else:
        selected_day = today
    time_slots = []
    if selected_day >= today:
        booked_hours = Termin.objects.filter(datum=selected_day).values_list('vreme', flat=True)
        for hour in range(0, 25):
            if hour in booked_hours:
                reservation = Termin.objects.filter(datum=selected_day, vreme=hour).first()
                if reservation.korisnik == request.user:
                    status = 'Moja rezervacija'
                    available = True
                elif reservation.korisnik is None:
                    status = 'Slobodno'
                    available = True
                else:
                    status = 'Zauzeto'
                    available = False
                time_slots.append({
                    'hour': hour,
                    'status': status,
                    'available': available
                })

    month_names = [
        'Januar', 'Februar', 'Mart', 'April', 'Maj', 'Jun',
        'Jul', 'Avgust', 'Septembar', 'Oktobar', 'Novembar', 'Decembar'
    ]

    prev_disabled = (month==today.month and year==today.year)

    show_modal = False
    modal_slot = None

    if request.method == 'POST' and 'confirm_slot' in request.POST:
        hour = int(request.POST['hour'])
        date_str = request.POST['date']
        slot_datetime = date.fromisoformat(date_str)

        modal_slot = {
            'hour': hour,
            'date': slot_datetime
        }
        show_modal = True

    if request.method == 'POST' and 'final_confirm' in request.POST:
        hour = int(request.POST['hour'])
        date_str = request.POST['date']
        slot_date = date.fromisoformat(date_str)
        termin = Termin.objects.filter(datum=slot_date, vreme=hour).first()
        termin.korisnik = request.user
        termin.save()
        return redirect(f'/reservations/?day={slot_date.isoformat()}&month={today.month}&year={today.year}')



    if request.method == "POST" and "cancel_reservation" in request.POST:
        reservation_id = request.POST.get("cancel_reservation")
        termin = Termin.objects.filter(idTer=reservation_id, korisnik=request.user).first()
        termin.korisnik = None
        termin.save()
        return redirect('reservations')

    user_reservations = Termin.objects.filter(korisnik=request.user).order_by('datum', 'vreme')
    context = {
        'days': days,
        'current_month': month,
        'current_year': year,
        'month_name': month_names[month-1],
        "prev_disabled": prev_disabled,
        'selected_day': selected_day,
        'time_slots': time_slots,
        'show_modal': show_modal,
        'modal_slot': modal_slot,
        'user_reservations': user_reservations,
    }

    return render(request, 'reservations.html', context)




def forgotPassword(request):
    """
    Prikazuje stranicu za resetovanje lozinke.
    Salje mejl sa linkom za resetovanje lozinke(u ovoj fazi salje link u konzolu.)
    """
    form = PasswordResetForm()

    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            users = Korisnik.objects.filter(email=email)

            if users.exists():
                for user in users:
                    subject = "Reset your password"
                    email_template_name = "password_reset_email.txt"
                    context = {
                        "email": user.email,
                        "domain": "localhost:8000",
                        "site_name": "MySite",
                        "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                        "user": user,
                        "token": default_token_generator.make_token(user),
                        "protocol": "http",
                    }
                    email_text = render_to_string(email_template_name, context)
                    send_mail(subject, email_text, settings.DEFAULT_FROM_EMAIL, [user.email])

                print("Email sent!")
                return redirect('password_reset_done')
            else:
                print("No user with that email.")

    return render(request, 'forgot-password.html', {'form': form})
