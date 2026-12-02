from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import Profile, Listing


def validate_image(image):

    if image and hasattr(image, 'size'):

        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                'Images cannot exceed 5 MB.'
            )

    return image


class StudentRegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2'
        ]

    def clean_email(self):

        email = self.cleaned_data['email'].strip().lower()

        if email.endswith('@studentx.com'):
            raise forms.ValidationError(
                'This email domain is reserved for StudentX administrators.'
            )

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'This email is already registered.'
            )

        return email


class PostForm(forms.Form):

    content = forms.CharField(
        max_length=2000,
        required=False
    )

    image = forms.ImageField(required=False)

    def clean_image(self):
        return validate_image(self.cleaned_data.get('image'))

    def clean(self):

        cleaned = super().clean()

        if not cleaned.get('content') and not cleaned.get('image'):
            raise forms.ValidationError(
                'Add text or an image to your post.'
            )

        return cleaned


class ProfileForm(forms.ModelForm):

    class Meta:
        model = Profile
        fields = ['avatar', 'bio', 'university', 'major']

    def clean_avatar(self):
        return validate_image(self.cleaned_data.get('avatar'))


class ListingForm(forms.ModelForm):

    class Meta:
        model = Listing
        fields = [
            'title',
            'description',
            'price',
            'category',
            'image'
        ]

    def clean_price(self):

        price = self.cleaned_data['price']

        if price < 0:
            raise forms.ValidationError(
                'Price cannot be negative.'
            )

        return price

    def clean_image(self):
        return validate_image(self.cleaned_data.get('image'))


class AccountForm(forms.ModelForm):

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

    
    def clean_email(self):

        email = self.cleaned_data['email'].strip().lower()

        if email.endswith('@studentx.com') and not self.instance.is_staff:
            raise forms.ValidationError(
                'This email domain is reserved for StudentX administrators.'
            )

        if self.instance.is_staff and not email.endswith('@studentx.com'):
            raise forms.ValidationError(
                'Administrators must use a StudentX email.'
            )

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk).exists():

            raise forms.ValidationError(
                'This email is already registered.'
            )

        return email