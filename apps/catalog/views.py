from django.shortcuts import render

from .models import Court, PricingRule, Service


def home_view(request):
    courts = Court.objects.all()
    return render(request, 'home.html', {'courts': courts})


def court_list_view(request):
    courts = Court.objects.all()
    return render(request, 'catalog/court_list.html', {'courts': courts})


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
        'consumables': active_services.filter(
            item_type=Service.ItemType.CONSUMABLE,
        ),
        'rentals': active_services.filter(
            item_type=Service.ItemType.RENTAL,
        ),
    })