from django import forms

from .models import Court, PricingRule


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


class PricingRuleForm(forms.ModelForm):
    """Kiểm tra bội số 30 phút và chồng lấn giờ nằm ở PricingRule.clean()."""

    class Meta:
        model = PricingRule
        fields = ['name', 'day_type', 'start_time', 'end_time', 'price_per_hour', 'is_active']
        widgets = {
            'start_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time', 'step': 1800}),
            'end_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time', 'step': 1800}),
        }
        error_messages = {
            'name': {'required': 'Vui lòng nhập tên khung giá.'},
            'day_type': {'required': 'Vui lòng chọn loại ngày.'},
            'start_time': {'required': 'Vui lòng nhập giờ bắt đầu.'},
            'end_time': {'required': 'Vui lòng nhập giờ kết thúc.'},
            'price_per_hour': {
                'required': 'Vui lòng nhập đơn giá.',
                'min_value': 'Đơn giá không được âm.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == 'is_active':
                css = 'form-check-input d-block'
            elif name == 'day_type':
                css = 'form-select'
            else:
                css = 'form-control'
            field.widget.attrs['class'] = css
