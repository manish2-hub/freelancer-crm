from django import forms

from .models import Command, Credential, ProjectInfra, Renewal


class _Bootstrap:
    def _style(self):
        for f in self.fields.values():
            w = f.widget
            if isinstance(w, forms.CheckboxInput):
                w.attrs['class'] = 'form-check-input'
            elif isinstance(w, forms.Select):
                w.attrs['class'] = 'form-select'
            else:
                w.attrs['class'] = 'form-control'


class ProjectInfraForm(_Bootstrap, forms.ModelForm):
    class Meta:
        model = ProjectInfra
        fields = ['client', 'project', 'name', 'site_url', 'server_ip', 'ssh_user', 'ssh_port', 'provider',
                  'server_path', 'local_path', 'github_url', 'db_engine', 'db_name', 'db_user', 'db_host',
                  'notes', 'monitor_enabled']
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._style()


class CommandForm(_Bootstrap, forms.ModelForm):
    class Meta:
        model = Command
        fields = ['label', 'command']
        widgets = {'command': forms.Textarea(attrs={'rows': 2, 'class': 'font-monospace'})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._style()


class CredentialForm(_Bootstrap, forms.ModelForm):
    infra = forms.ModelChoiceField(queryset=ProjectInfra.objects.select_related('client'), required=False,
                                   label='Project / server', empty_label='— select project —')
    secret = forms.CharField(widget=forms.Textarea(attrs={'rows': 3, 'autocomplete': 'off'}),
                             help_text='Stored AES-encrypted. Leave blank when editing to keep the current value.',
                             required=False)

    class Meta:
        model = Credential
        fields = ['infra', 'kind', 'label', 'username']

    def __init__(self, *a, hide_infra=False, **k):
        super().__init__(*a, **k)
        self.fields['infra'].label_from_instance = lambda o: f'{o.name} — {o.client.display_name}'
        if hide_infra:
            del self.fields['infra']
        else:
            self.fields['infra'].required = True
        self._style()

    def clean_secret(self):
        s = self.cleaned_data.get('secret', '')
        if not self.instance.pk and not s:
            raise forms.ValidationError('Secret value is required.')
        return s


class RenewalForm(_Bootstrap, forms.ModelForm):
    class Meta:
        model = Renewal
        fields = ['kind', 'title', 'client', 'infra', 'expiry_date', 'cost', 'billed_to_client', 'cycle_months',
                  'auto_renew', 'is_active', 'notes']
        widgets = {'expiry_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                   'notes': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._style()


class PinForm(forms.Form):
    pin = forms.CharField(min_length=6, widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
                          help_text='At least 6 characters.')
    pin_confirm = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}))

    def clean(self):
        c = super().clean()
        if c.get('pin') != c.get('pin_confirm'):
            raise forms.ValidationError('PINs do not match.')
        return c
