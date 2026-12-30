from django import forms

from .models import Court


class CourtForm(forms.ModelForm):
    class Meta:
        model = Court
        fields = ['code', 'name', 'surface_type', 'image', 'description', 'status']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}
        error_messages = {
            'code': {
                'required': 'Vui lòng nhập mã sân.',
                'unique': 'Mã sân này đã tồn tại.',
            },
            'name': {'required': 'Vui lòng nhập tên sân.'},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = 'form-select' if name == 'status' else 'form-control'
            field.widget.attrs['class'] = css

    def clean_code(self):
        return self.cleaned_data['code'].strip().upper()
