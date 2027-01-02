from django.db.models import Max, Min, Q
from django.shortcuts import render

from .models import Court, PricingRule, Service


def home_view(request):
    all_courts = Court.objects.all()
    featured_courts = list(all_courts[:4])
    active_courts_count = all_courts.filter(status=Court.Status.ACTIVE).count()
    min_price = (
        PricingRule.objects.filter(is_active=True)
        .aggregate(min_price=Min('price_per_hour'))['min_price']
    )
    active_services_count = Service.objects.filter(
        status=Service.Status.ACTIVE
    ).count()

    return render(request, 'home.html', {
        'courts': featured_courts,
        'total_courts': all_courts.count(),
        'active_courts_count': active_courts_count,
        'min_price': min_price,
        'active_services_count': active_services_count,
    })


def court_list_view(request):
    all_courts = Court.objects.all()
    selected_status = request.GET.get('status', '').strip().upper()
    search_query = request.GET.get('q', '').strip()

    valid_statuses = {choice[0] for choice in Court.Status.choices}
    courts = all_courts
    if selected_status in valid_statuses:
        courts = courts.filter(status=selected_status)
    else:
        selected_status = ''

    if search_query:
        courts = courts.filter(
            Q(code__icontains=search_query)
            | Q(name__icontains=search_query)
            | Q(surface_type__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    return render(request, 'catalog/court_list.html', {
        'courts': courts,
        'selected_status': selected_status,
        'search_query': search_query,
        'all_count': all_courts.count(),
        'active_count': all_courts.filter(status=Court.Status.ACTIVE).count(),
        'maintenance_count': all_courts.filter(status=Court.Status.MAINTENANCE).count(),
        'inactive_count': all_courts.filter(status=Court.Status.INACTIVE).count(),
    })


def pricing_view(request):
    weekday_rules = PricingRule.objects.filter(
        is_active=True,
        day_type=PricingRule.DayType.WEEKDAY,
    )
    weekend_rules = PricingRule.objects.filter(
        is_active=True,
        day_type=PricingRule.DayType.WEEKEND,
    )
    active_services = Service.objects.filter(status=Service.Status.ACTIVE)

    return render(request, 'catalog/pricing.html', {
        'weekday_rules': weekday_rules,
        'weekend_rules': weekend_rules,
        'weekday_peak_price': weekday_rules.aggregate(m=Max('price_per_hour'))['m'],
        'weekend_peak_price': weekend_rules.aggregate(m=Max('price_per_hour'))['m'],
        'consumables': active_services.filter(
            item_type=Service.ItemType.CONSUMABLE,
        ),
        'rentals': active_services.filter(
            item_type=Service.ItemType.RENTAL,
        ),
    })
