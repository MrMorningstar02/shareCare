from django import forms
from .models import UploadedFile
from django.core.exceptions import ValidationError

def validate_file_size(value):
    filesize = value.size
    
    if filesize > 100 * 1024 * 1024: # 100MB
        raise ValidationError("The maximum file size that can be uploaded is 100MB")
    else:
        return value

class FileUploadForm(forms.ModelForm):
    file = forms.FileField(validators=[validate_file_size])
    password = forms.CharField(widget=forms.PasswordInput(), required=False, help_text="Optional: Set a password for this file.")

    class Meta:
        model = UploadedFile
        fields = ['file', 'password']
