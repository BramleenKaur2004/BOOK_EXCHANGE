from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.forms import AuthenticationForm
from .models import Profile
from .validators import validate_avatar


class SignUpForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'e.g. resident@university.ac.uk', 'class': 'form-input'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Choose a strong password', 'class': 'form-input'}),
        help_text="At least 8 characters, containing letters and numbers."
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm your password', 'class': 'form-input'}),
        label="Confirm Password"
    )
    room_number = forms.CharField(
        required=False,
        label="Room / Block Number",
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Block C, Flat 204', 'class': 'form-input'})
    )
    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Tell fellow residents about your course / research…', 'class': 'form-textarea'})
    )
    avatar = forms.ImageField(
        required=False,
        validators=[validate_avatar],
        widget=forms.FileInput(attrs={'class': 'form-file-input', 'accept': '.jpg,.jpeg,.png,.webp'})
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'Choose a username', 'class': 'form-input'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm:
            if password != password_confirm:
                self.add_error('password_confirm', "Passwords do not match.")
            else:
                validate_password(password)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            # User profile is auto-created by signal; update its fields
            profile = user.profile
            profile.room_number = self.cleaned_data.get('room_number', '')
            profile.bio = self.cleaned_data.get('bio', '')
            if self.cleaned_data.get('avatar'):
                profile.avatar = self.cleaned_data.get('avatar')
            profile.save()
        return user


class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'placeholder': 'Enter your username', 'class': 'form-input', 'autofocus': True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter your password', 'class': 'form-input'})
    )


class ProfileUpdateForm(forms.ModelForm):
    avatar = forms.ImageField(
        required=False,
        validators=[validate_avatar],
        widget=forms.FileInput(attrs={'class': 'form-file-input', 'accept': '.jpg,.jpeg,.png,.webp'})
    )

    class Meta:
        model = Profile
        fields = ['avatar', 'room_number', 'bio']
        widgets = {
            'room_number': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Block A, Flat 101'}),
            'bio': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 4, 'placeholder': 'Your study field or reading interests...'}),
        }


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-input'}),
            'last_name': forms.TextInput(attrs={'class': 'form-input'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email
