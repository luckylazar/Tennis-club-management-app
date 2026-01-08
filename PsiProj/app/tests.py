# Lazar Jevtovic 85/2022
# Lazar Vukicevic 0574/2022

#----- LAZAR V START ----#
from django.contrib.auth import get_user_model
from selenium.webdriver import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.models import  Mec
from django.contrib.auth.models import User
import time
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, Client
from django.urls import reverse
from app.models import Korisnik, AdminPanel, Termin
from selenium import webdriver
from selenium.webdriver.common.by import By



User = get_user_model()


class PrijavaULiguSeleniumTests(StaticLiveServerTestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="lazar@gmail.com", password="vukicevic12345")
        # Liga inicijalno aktivna (menjamo po scenariju u samim testovima)
        self.panel = AdminPanel.objects.create(LigaAktivna=True, TurnirAktivan=False, NazivTurnira="")

        opts = Options()
        opts.add_experimental_option("prefs", {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
        })
        opts.add_argument("--disable-save-password-bubble")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--disable-infobars")

        self.browser = webdriver.Chrome(options=opts)
        self.base = self.live_server_url

        # Analogno turniru: dugme za prijavu u ligu
        self.PRIJAVI_BTN = "#joinLeagueBtn"

    def tearDown(self):
        self.browser.quit()


    def _login(self, email, pwd):
        self.browser.get(self.base + "/login/")
        time.sleep(1)
        self.browser.find_element(By.NAME, "username").send_keys(email)
        self.browser.find_element(By.NAME, "password").send_keys(pwd)
        self.browser.find_element(By.CSS_SELECTOR, "button[type='submit'],input[type='submit']").click()
        WebDriverWait(self.browser, 7).until(EC.url_contains("/"))
        try:
            self.browser.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        except Exception:
            pass

    def _open_liga_and_click(self):
        self.browser.get(self.base + "/league/")
        WebDriverWait(self.browser, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, self.PRIJAVI_BTN))
        ).click()

    # SCENARIJI

    def test_uspesna_prijava_liga_ui(self):
        # Liga aktivna, korisnik nije prijavljen
        self.panel.LigaAktivna = True
        self.panel.save()
        self.user.status_liga = False
        self.user.save()
        self.panel.refresh_from_db()

        self._login("lazar@gmail.com", "vukicevic12345")
        self._open_liga_and_click()

        WebDriverWait(self.browser, 10).until(
            EC.any_of(
                EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "Uspešno ste prijavljeni za ligu!"),
                EC.presence_of_element_located((By.CSS_SELECTOR, ".messagelist li.success,.message-success")),
            )
        )
        self.user.refresh_from_db()
        assert self.user.status_liga is True, "Korisnik nije prijavljen u ligu."

    def test_vec_prijavljen_korisnik_liga_ui(self):
        # Liga aktivna, ali korisnik je već prijavljen
        self.panel.LigaAktivna = True
        self.panel.save()
        self.user.status_liga = True
        self.user.save()
        self.panel.refresh_from_db()

        self._login("lazar@gmail.com", "vukicevic12345")
        self.browser.get(self.base + "/league/")

        # Ako dugme postoji i kliknemo, očekujemo poruku da je već prijavljen
        btns = self.browser.find_elements(By.CSS_SELECTOR, self.PRIJAVI_BTN)
        if btns:
            btns[0].click()
            WebDriverWait(self.browser, 10).until(
                EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "Korisnik je vec prijavljen u ligu.")

            )

        self.user.refresh_from_db()
        assert self.user.status_liga is True, "status_liga ne sme da se promeni (korisnik već prijavljen)."

    def test_liga_nije_aktivna_ui(self):
        # Liga nije aktivna
        self.panel.LigaAktivna = False
        self.panel.save()
        self.user.status_liga = False
        self.user.save()
        self.panel.refresh_from_db()
        self._login("lazar@gmail.com", "vukicevic12345")
        self._open_liga_and_click()
        WebDriverWait(self.browser, 7).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "Liga nije aktivna")
        )

        # Ako dugme postoji i kliknemo, očekujemo poruku o zatvorenim prijavama
        btns = self.browser.find_elements(By.CSS_SELECTOR, self.PRIJAVI_BTN)
        if btns:
            btns[0].click()
            WebDriverWait(self.browser, 10).until(
                EC.any_of(
                    EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "Liga nije aktivna"),
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".messagelist li.error,.alert-danger")),
                )
            )

        self.user.refresh_from_db()
        assert self.user.status_liga is False, "status_liga ne sme postati True kada liga nije aktivna."


class ResetovanjeLosinkeSeleniumTests(StaticLiveServerTestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="lazar@gmail.com", password="vukicevic12345")
        
        opts = Options()
        opts.add_experimental_option("prefs", {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
        })
        opts.add_argument("--disable-save-password-bubble")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--disable-infobars")
        
        self.browser = webdriver.Chrome(options=opts)
        self.base = self.live_server_url

    def tearDown(self):
        self.browser.quit()

    def test_zahtev_za_reset_lozinke_ui(self):
        """Test slanja zahteva za resetovanje lozinke"""
        # Otvori stranicu za forgot password
        self.browser.get(self.base + "/forgot-password/")
        time.sleep(1)
        
        # Popuni email polje
        email_input = self.browser.find_element(By.NAME, "email")
        email_input.send_keys("lazar@gmail.com")
        
        # Klikni na dugme za slanje
        self.browser.find_element(By.CSS_SELECTOR, "button[type='submit'],input[type='submit']").click()
        
        # Čekaj da se pojavi poruka o uspehu ili redirekcija na done stranicu
        WebDriverWait(self.browser, 10).until(
            EC.any_of(
                EC.url_contains("/password_reset/done/"),
                EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "poslat"),
            )
        )
        
        # Proveri da li je email poslat (u test okruženju ne šalje se stvarno)
        current_url = self.browser.current_url
        assert "/password_reset/done/" in current_url or "poslat" in self.browser.page_source.lower()

    def test_nepostojeci_email_reset_lozinke_ui(self):
        """Test pokušaja resetovanja sa nepostojećim email-om"""

        self.browser.get(self.base + "/forgot-password/")
        time.sleep(1)
        
        email_input = self.browser.find_element(By.NAME, "email")
        email_input.send_keys("nepostojeci@email.com")
        
        self.browser.find_element(By.CSS_SELECTOR, "button[type='submit'],input[type='submit']").click()
        
        time.sleep(2)

        assert "/forgot-password/" in self.browser.current_url

# ----- UNIT TESTOVI ZA VIEWS -----

class PrijavaULiguViewTests(TestCase):
    """Unit testovi za league view - prijava u ligu"""

    def setUp(self):
        """Priprema podataka pre svakog testa"""
        self.client = Client()
        self.user = User.objects.create_user(
            email="lazar@gmail.com",
            password="vukicevic12345"
        )
        self.panel = AdminPanel.objects.create(
            LigaAktivna=True,
            TurnirAktivan=False
        )

    def test_league_get_request(self):
        """Test GET zahteva - prikaz stranice lige"""
        response = self.client.get(reverse('league'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'league.html')
        self.assertIn('igraci', response.context)

    def test_uspesna_prijava_u_ligu(self):
        """Test uspešne prijave korisnika u ligu"""
        # Proveri početno stanje
        self.assertFalse(self.user.status_liga)

        # Uloguj korisnika
        self.client.login(email="lazar@gmail.com", password="vukicevic12345")

        # Pošalji POST zahtev
        response = self.client.post(reverse('league'))

        # Proveri da postoji success poruka
        messages = list(response.wsgi_request._messages)
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Uspešno ste prijavljeni za ligu!')

        # Proveri da je korisnik prijavljen u bazi
        self.user.refresh_from_db()
        self.assertTrue(self.user.status_liga)

    def test_vec_prijavljen_korisnik_liga(self):
        """Test pokušaja prijave već prijavljenog korisnika"""
        # Postavi korisnika kao već prijavljenog
        self.user.status_liga = True
        self.user.save()

        self.client.login(email="lazar@gmail.com", password="vukicevic12345")
        response = self.client.post(reverse('league'))

        # Proveri error poruku
        messages = list(response.wsgi_request._messages)
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Korisnik je vec prijavljen u ligu.')

        # Proveri da status ostaje True
        self.user.refresh_from_db()
        self.assertTrue(self.user.status_liga)

    def test_liga_nije_aktivna(self):
        """Test prijave kada liga nije aktivna"""
        # Deaktiviraj ligu
        self.panel.LigaAktivna = False
        self.panel.save()

        self.client.login(email="lazar@gmail.com", password="vukicevic12345")
        response = self.client.post(reverse('league'))

        # Proveri error poruku
        messages = list(response.wsgi_request._messages)
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Liga nije aktivna')

        # Proveri da korisnik NIJE prijavljen
        self.user.refresh_from_db()
        self.assertFalse(self.user.status_liga)

    def test_admin_ne_moze_da_se_prijavi(self):
        """Test da admin ne može da se prijavi u ligu"""
        admin = User.objects.create_superuser(
            email="admin@gmail.com",
            password="admin123"
        )

        self.client.login(email="admin@gmail.com", password="admin123")
        response = self.client.post(reverse('league'))

        # Proveri error poruku
        messages = list(response.wsgi_request._messages)
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Admin ne moze da se prijavi za ligu.')

    def test_lista_igraca_sortirano_po_pobedama(self):
        """Test da se igraci sortiraju po broju pobeda"""
        # Kreiraj igrače sa različitim brojem pobeda
        igrac1 = User.objects.create_user(
            email="igrac1@gmail.com",
            password="pass123"
        )
        igrac1.status_liga = True
        igrac1.pobede = 10
        igrac1.save()

        igrac2 = User.objects.create_user(
            email="igrac2@gmail.com",
            password="pass123"
        )
        igrac2.status_liga = True
        igrac2.pobede = 20
        igrac2.save()

        response = self.client.get(reverse('league'))

        # Proveri da su igrači sortirani po pobedama (descending)
        igraci = list(response.context['igraci'])
        self.assertEqual(igraci[0].email, "igrac2@gmail.com")  # Više pobeda
        self.assertEqual(igraci[1].email, "igrac1@gmail.com")  # Manje pobeda


class ResetovanjeLosinkeViewTests(TestCase):
    """Unit testovi za forgotPassword view"""

    def setUp(self):
        """Priprema podataka pre svakog testa"""
        self.client = Client()
        self.user = User.objects.create_user(
            email="lazar@gmail.com",
            password="vukicevic12345"
        )

    def test_forgot_password_get_request(self):
        """Test GET zahteva - prikaz forme za reset lozinke"""
        response = self.client.get(reverse('forgot-password'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forgot-password.html')
        self.assertIn('form', response.context)

    def test_uspesno_slanje_zahteva_za_reset(self):
        """Test uspešnog slanja zahteva za resetovanje lozinke"""
        response = self.client.post(reverse('forgot-password'), {
            'email': 'lazar@gmail.com'
        })

        # Proveri redirekciju na done stranicu
        self.assertRedirects(response, reverse('password_reset_done'))

    def test_nepostojeci_email_reset(self):
        """Test slanja zahteva sa nepostojećim emailom"""
        response = self.client.post(reverse('forgot-password'), {
            'email': 'nepostojeci@gmail.com'
        })

        # Ne redirektuje kada user ne postoji (ostaje na istoj stranici)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forgot-password.html')


    def test_nevalidan_email_format(self):
        """Test slanja nevažećeg email formata"""
        response = self.client.post(reverse('forgot-password'), {
            'email': 'nevalidanemail'
        })

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forgot-password.html')
        # Forma će imati grešku zbog nevažećeg formata
        self.assertFalse(response.context['form'].is_valid())


class MecResultatTests(TestCase):
    """Unit testovi za unošenje rezultata meča"""

    def setUp(self):
        """Priprema podataka - kreiranje kompletne strukture turnira"""
        # Kreiraj igrače
        self.igrac1 = User.objects.create_user(
            email="igrac1@gmail.com",
            password="pass123",
            first_name="Petar",
            last_name="Petrovic"
        )
        self.igrac2 = User.objects.create_user(
            email="igrac2@gmail.com",
            password="pass123",
            first_name="Marko",
            last_name="Markovic"
        )
        self.igrac3 = User.objects.create_user(
            email="igrac3@gmail.com",
            password="pass123",
            first_name="Jovan",
            last_name="Jovanovic"
        )
        self.igrac4 = User.objects.create_user(
            email="igrac4@gmail.com",
            password="pass123",
            first_name="Milan",
            last_name="Milanovic"
        )

        # Kreiraj sve mečeve turnira (kao što radi kreiraj_turnir)
        # Struktura: pozicije 1-8 (osmine), 9-12 (četvrtfinale), 13-14 (polufinale), 15 (finale)
        for i in range(1, 16):
            Mec.objects.create(pozicija=i)

        # Postavi igrače na prvi meč
        self.mec = Mec.objects.get(pozicija=1)
        self.mec.idK1 = self.igrac1
        self.mec.idK2 = self.igrac2
        self.mec.save()

        # Postavi još jedan meč sa igračima (za testiranje update-a)
        self.mec2 = Mec.objects.get(pozicija=2)
        self.mec2.idK1 = self.igrac3
        self.mec2.idK2 = self.igrac4
        self.mec2.save()

    def test_unosenje_svih_setova(self):
        """Test unošenja kompletnog rezultata (3 seta)"""
        self.mec.set11 = 6
        self.mec.set12 = 4
        self.mec.set21 = 3
        self.mec.set22 = 6
        self.mec.set31 = 7
        self.mec.set32 = 5
        self.mec.save()

        self.mec.refresh_from_db()
        self.assertEqual(self.mec.set11, 6)
        self.assertEqual(self.mec.set12, 4)
        self.assertEqual(self.mec.set21, 3)
        self.assertEqual(self.mec.set22, 6)
        self.assertEqual(self.mec.set31, 7)
        self.assertEqual(self.mec.set32, 5)

    def test_inicijalno_setovi_su_null(self):
        """Test da su setovi inicijalno None/null"""
        novi_mec = Mec.objects.create(
            pozicija=2,
            idK1=self.igrac1,
            idK2=self.igrac2
        )

        self.assertIsNone(novi_mec.set11)
        self.assertIsNone(novi_mec.set12)
        self.assertIsNone(novi_mec.set21)
        self.assertIsNone(novi_mec.set22)
        self.assertIsNone(novi_mec.set31)
        self.assertIsNone(novi_mec.set32)

    def test_promena_rezultata(self):
        """Test izmene već unetog rezultata"""
        # Unesi početni rezultat
        self.mec.set11 = 6
        self.mec.set12 = 4
        self.mec.save()

        # Promeni rezultat
        self.mec.set11 = 7
        self.mec.set12 = 5
        self.mec.save()

        self.mec.refresh_from_db()
        self.assertEqual(self.mec.set11, 7)
        self.assertEqual(self.mec.set12, 5)


#----- LAZAR V END ----#
        


