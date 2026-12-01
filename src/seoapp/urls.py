from django.urls import path

from seoapp.views import (
    dating_text_rewrites,
    glossary_view,
    growth_resource,
    pickup_category_detail,
    pickup_line_detail,
    pickup_lines_index,
    situation_index,
    situation_landing,
)


urlpatterns = [
    path('pickup-lines/', pickup_lines_index, name='pickup_lines_index'),
    path(
        'pickup-lines/<slug:category_slug>/',
        pickup_category_detail,
        name='pickup_category_detail',
    ),
    path(
        'pickup-lines/<slug:category_slug>/<slug:topic_slug>/',
        pickup_line_detail,
        name='pickup_line_detail',
    ),
    path('situations/', situation_index, name='situation_index'),
    path('situations/dating-text-rewrites/', dating_text_rewrites, name='dating_text_rewrites'),
    path('situations/reply-decision-guide/', growth_resource,
         {'route_name': 'reply_decision_guide'}, name='reply_decision_guide'),
    path('situations/first-date-texting-checklist/', growth_resource,
         {'route_name': 'first_date_texting_checklist'}, name='first_date_texting_checklist'),
    path('situations/<slug:slug>/', situation_landing, name='situation_landing'),
    path('glossary/', glossary_view, name='glossary'),
]
