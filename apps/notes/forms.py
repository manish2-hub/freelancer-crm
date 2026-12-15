from django import forms
from .models import Note

class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        exclude = ['created_by', 'created_at', 'updated_at']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 6}),
            'related_to': forms.Select(attrs={'class': 'form-select'}),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'project': forms.Select(attrs={'class': 'form-select'}),
            'lead': forms.Select(attrs={'class': 'form-select'}),
            'is_pinned': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'color': forms.Select(attrs={'class': 'form-select'}, choices=[
                ('yellow', 'Yellow'), ('blue', 'Blue'), ('green', 'Green'),
                ('pink', 'Pink'), ('purple', 'Purple'), ('orange', 'Orange'),
            ]),
            'tags': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'tag1, tag2'}),
        }
