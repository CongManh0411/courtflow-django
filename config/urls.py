"""Root URL configuration for CourtFlow."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.catalog.views import court_list_view, home_view, pricing_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    # Route công khai thống nhất theo W1.2 / W1.5 (W2.1)
    path('courts/', court_list_view, name='court_list'),
    path('pricing/', pricing_view, name='pricing'),
    path('accounts/', include('apps.accounts.urls')),
    # Giữ tiền tố /catalog/ cho các route quản trị CRUD (/catalog/admin/...)
    path('catalog/', include('apps.catalog.urls')),
    path('bookings/', include('apps.bookings.urls')),
    path('pos/', include('apps.pos.urls')),
    path('reports/', include('apps.reports.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
