from datetime import date, datetime

from django.contrib.auth.base_user import BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.auth.models import AbstractUser

from Django import settings
#Lazar Jevtovic 85/2022

class KorisnikManager(BaseUserManager):
    """
    Manager za Korisnik klasu, jer se nalog pravi sa email i password umesto username i password
    """
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Korisnik mora imati email adresu')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(email, password, **extra_fields)


class Korisnik(AbstractUser):
    """
    Prosirena Django klasa User sa svim potrebnim atributima za korisnika.
    Atributi: status_lige, mecevi, mecevi_ikada, pobede, pobede_ikada, porazi, porazi_ikada
    Korisnik za username koristi email.
    """
    username = None
    email = models.EmailField(unique=True)

    status_liga = models.BooleanField(default=False)
    mecevi = models.IntegerField(default=0)
    mecevi_ikada = models.IntegerField(default=0)
    pobede = models.IntegerField(default=0)
    pobede_ikada = models.IntegerField(default=0)
    porazi = models.IntegerField(default=0)
    porazi_ikada = models.IntegerField(default=0)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = KorisnikManager()

    def __str__(self):
        return self.email

class AdminPanel(models.Model):
    """
    Klasa AdminPanel u bazi ima samo jedan red i sluzi za cuvanje globalnih promenljivih:
    LigaAktivna
    TurnirAktivan
    NazivTurnira
    Metode ove klase se pozivaju iz Django admin panela
    """
    id = models.AutoField(primary_key=True)
    LigaAktivna = models.BooleanField(default=False)
    TurnirAktivan = models.BooleanField(default=False)
    NazivTurnira = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return "AdminPanel"

    def toggle_liga(self):
        self.LigaAktivna = not self.LigaAktivna
        self.save()

    def reset_liga(self):
        Korisnik.objects.update(mecevi=0, pobede=0, porazi=0)
        self.save()

    def kreiraj_turnir(self, naziv):
        self.NazivTurnira = naziv
        self.TurnirAktivan = True
        self.save()

        Turnir.objects.all().delete()
        Mec.objects.all().delete()

        for i in range(1, 17):
            Mec.objects.create(pozicija=i)

class Termin(models.Model):
    """
    Klasa Termin(idTer, datum, vreme, korisnik)
    Metoda clean se poziva kada admin popunjava formu za dodavanje termina
    """
    idTer = models.AutoField(primary_key=True)
    datum = models.DateField()
    SATI = [(i, f"{i}:00") for i in range(0, 25)]
    vreme = models.IntegerField(choices=SATI)
    korisnik = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        null=True, blank=True,
        related_name='termini'
    )

    class Meta:
        unique_together = ('datum', 'vreme')

    def __str__(self):
        return f"{self.datum} u {self.vreme}h"

    def clean(self):
        today = date.today()
        today_hour = datetime.now().hour
        if self.datum < today or (self.datum==today and self.vreme < today_hour):
            raise ValidationError(f"Termin nije dodat jer je vec prosao.")


class Turnir(models.Model):
    """
    Klasa turnir cuva sve prijavljene ucesnike za turnir (max 16), sa njihovim pozicijama u kosturu turnira, koje se dodeljuju po redosledu prijava.
    """
    idT = models.AutoField(primary_key=True)
    korisnik = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        db_column='idK',
        related_name='turniri'
    )
    pozicija = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"Turnir {self.idT} - {self.korisnik.email} (pozicija: {self.pozicija})"

class Mec(models.Model):
    """
    Klasa Mec cuva stanje svakog od meceva u kosturu turnira.
    Za svaki mec se pamti izmedju koja dva igraca se igra, i rezultati svakog od igraca u 2 do 3 seta kao i pozicija u kosturu.
    Metode ove klase se pozivaju kada admin unosi rezultate meca turnira, kako bi se oni validirali, i po potrebi azuriral odgovarajuci mecevi u narednoj fazi turnira.
    """
    idM = models.AutoField(primary_key=True)
    pozicija = models.IntegerField()
    idK1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='idK1',
        null=True,
        blank=True
    )
    idK2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='idK2',
        null=True,
        blank=True
    )
    set11 = models.IntegerField(null=True, blank=True)
    set12 = models.IntegerField(null=True, blank=True)
    set21 = models.IntegerField(null=True, blank=True)
    set22 = models.IntegerField(null=True, blank=True)
    set31 = models.IntegerField(null=True, blank=True)
    set32 = models.IntegerField(null=True, blank=True)

    def __str__(self):
        igrac1_email = self.idK1.email if self.idK1 else ""
        igrac2_email = self.idK2.email if self.idK2 else ""
        return f"Mec {self.idM}: {igrac1_email} vs {igrac2_email}"

    def poredjenje(self, set11, set12, set21, set22, set31, set32):
        if set11 is None and set12 is None and set21 is None and set22 is None and set31 is None and set32 is None:
            return 0
        if set11 is None or set12 is None or set21 is None or set22 is None:
            return -1
        if set31 is None and set32 is not None:
            return -1
        if set32 is None and set31 is not None:
            return -1
        if set11 > set12:
            if set21 > set22:
                return 1
            if set31 is None or set32 is None:
                return -1
            if set31 > set32:
                return 1
            return 2
        else:
            if set21 < set22:
                return 2
            if set31 is None or set32 is None:
                return -1
            if set31 < set32:
                return 2
            return 1

    def clean(self):
        setovi = [
            (self.set11, self.set12),
            (self.set21, self.set22),
            (self.set31, self.set32),
        ]

        rez = self.poredjenje(self.set11, self.set12, self.set21, self.set22, self.set31, self.set32)
        if rez == -1:
            raise ValidationError(f"Rezultatu fali uneta vrednost.")

        if rez == 0:
            return

        for i, (a, b) in enumerate(setovi):
            if a is not None or b is not None:
                if not ((a==7 and (b==6 or b==5)) or (a==6 and b>=0 and b<=4) or (b==7 and (a==6 or a==5)) or (b==6 and a>=0 and a<=4)):
                    print(a, b)
                    raise ValidationError(f"Set{i+1} nema validne vrednosti.")

    def save(self, *args, **kwargs):
        # Pre nego što sačuvamo, proverimo da li postoji promena rezultata
        if self.pk:  # postoji u bazi
            old = Mec.objects.get(pk=self.pk)

            def changed(a, b):
                return a!=b or (a is None and not b is None) or (b is None and not a is None)


            # Ako su setovi promenjeni
            if any([
                changed(self.set11, old.set11),
                changed(self.set12, old.set12),
                changed(self.set21, old.set21),
                changed(self.set22, old.set22),
                changed(self.set31, old.set31),
                changed(self.set32, old.set32),
            ]):
                if self.pozicija != 15:
                    self.update(9 + (self.pozicija - 1) // 2, self.pozicija, self.poredjenje(self.set11, self.set12, self.set21, self.set22, self.set31, self.set32))
        super().save(*args, **kwargs)

    def update(self, mec_pozicija, mecPre_pozicija, mecPre_pobednik):
        mec = Mec.objects.get(pozicija=mec_pozicija)
        if(mecPre_pozicija == 2*(mec_pozicija-9)+1):
            mec1 = Mec.objects.get(pozicija=2 * (mec_pozicija - 9) + 1)
            if(mecPre_pobednik==0):
                mec.idK1 = None
            elif(mecPre_pobednik==1):
                mec.idK1 = mec1.idK1
            else:
                mec.idK1 = mec1.idK2
        elif(mecPre_pozicija == 2*(mec_pozicija-9)+2):
            mec2 = Mec.objects.get(pozicija=2 * (mec_pozicija - 9) + 2)
            if(mecPre_pobednik==0):
                mec.idK2 = None
            elif(mecPre_pobednik==1):
                mec.idK2 = mec2.idK1
            else:
                mec.idK2 = mec2.idK2
        mec.save()