from django.contrib.auth.forms import UserCreationForm

from app.models import Korisnik
#Lazar Jevtovic 85/2022

class RegisterForm(UserCreationForm):
    """
    Izmenjena register forma da radi sa emailom umesto username i obaveznim imenom i prezimenom.
    """
    class Meta:
        model = Korisnik
        fields = ['first_name', 'last_name', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True