from django.contrib import messages
from django.shortcuts import redirect, render


def home_view(request):
    """Trang chào mừng CourtFlow cho Tuần 1 (kèm dữ liệu mẫu 3 sân cho Lab 1)."""
    sample_courts = [
        {
            'code': 'SAN01',
            'name': 'Sân 01 – Thảm Yonex chuẩn thi đấu',
            'surface_type': 'Thảm PVC Yonex',
            'status': 'ACTIVE',
            'status_label': 'Sẵn sàng',
            'badge_class': 'bg-success',
        },
        {
            'code': 'SAN02',
            'name': 'Sân 02 – Thảm PVC tiêu chuẩn',
            'surface_type': 'Thảm PVC',
            'status': 'ACTIVE',
            'status_label': 'Sẵn sàng',
            'badge_class': 'bg-success',
        },
        {
            'code': 'SAN08',
            'name': 'Sân 08 – Đang thay đèn LED',
            'surface_type': 'Thảm PVC',
            'status': 'MAINTENANCE',
            'status_label': 'Đang bảo trì',
            'badge_class': 'bg-warning text-dark',
        },
    ]
    return render(request, 'home.html', {'sample_courts': sample_courts})

def practice_view(request):
    """Trang thực hành Lab 1 - Buổi 2 (VietAnh)."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if name:
            messages.success(request, f'Xin chào {name}! Form POST đã gửi thành công.')
        else:
            messages.error(request, 'Vui lòng nhập tên trước khi gửi.')
        return redirect('catalog:practice')

    courts = [
        {'code': 'SAN01', 'name': 'Sân 01', 'status_label': 'Sẵn sàng', 'badge_class': 'bg-success'},
        {'code': 'SAN02', 'name': 'Sân 02', 'status_label': 'Đang chơi', 'badge_class': 'bg-secondary'},
        {'code': 'SAN08', 'name': 'Sân 08', 'status_label': 'Đang bảo trì', 'badge_class': 'bg-warning text-dark'},
    ]
    return render(request, 'practice.html', {'courts': courts})