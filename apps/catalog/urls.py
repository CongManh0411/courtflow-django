"""URL configuration cho phần quản trị CRUD của app catalog (/catalog/admin/...).

Lưu ý (W2.1): Các trang công khai '/', '/courts/', '/pricing/' được map trực tiếp
tại config/urls.py theo Sitemap W1.5.
"""

from django.urls import path

from . import views_admin

app_name = 'catalog'

urlpatterns = [
    path('admin/courts/', views_admin.court_manage_list, name='court_manage_list'),
    path('admin/courts/add/', views_admin.court_edit, name='court_add'),
    path('admin/courts/<int:pk>/edit/', views_admin.court_edit, name='court_edit'),
    path('admin/pricing/', views_admin.pricing_manage_list, name='pricing_manage_list'),
    path('admin/pricing/add/', views_admin.pricing_edit, name='pricing_add'),
    path('admin/pricing/<int:pk>/edit/', views_admin.pricing_edit, name='pricing_edit'),
]
