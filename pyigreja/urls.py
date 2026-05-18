import os

from django.urls import include, path, re_path
from django.contrib import admin
from django.views.static import serve as static_serve
from cadastro import views
from pyigreja import settings

admin.site.enable_nav_sidebar = False

# Branding is environment-driven so a fork can drop in its own name without
# touching code. Defaults are placeholders for the public/demo build.
_BASE_TITLE = os.environ.get("SITE_TITLE", "Your Church Name")
_SHORT_TITLE = os.environ.get("SITE_SHORT_TITLE", "Admin")
_LABEL = settings.ENVIRONMENT_LABEL.strip() if settings.ENVIRONMENT_LABEL else ""
admin.site.site_header = f"{_BASE_TITLE} {_LABEL}".strip()
admin.site.site_title = f"{_SHORT_TITLE} {_LABEL}".strip()
admin.site.index_title = "Site administration"

urlpatterns = [
    path('', views.index, name='home'),

    path('igreja/', include('cadastro.urls')),

    path('admin/', admin.site.urls),
    re_path(r'^media/(?P<path>.*)$', static_serve, {'document_root': settings.MEDIA_ROOT}),
]
