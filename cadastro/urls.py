from django.urls import path, re_path
from django.contrib.auth.decorators import login_required
from django.views.generic import TemplateView
from cadastro import views
from cadastro.celular.incluirVisitante import IncluirVisitante
from cadastro.diario.diarioAdicionaAlunos import DiarioAdicionaAlunos
from cadastro.relatorios.relatorioFrequencia import RelatorioFrequencia

urlpatterns = [
    path('', views.index, name='home'),
    path('relatorios/frequencia', login_required(RelatorioFrequencia.as_view()), name='relatoriofrequencia'),
    re_path(r'^diario/addAlunos', login_required(DiarioAdicionaAlunos.as_view()), name='diarioadicionaalunos'),
    re_path(r'^relatorios/', login_required(TemplateView.as_view(template_name="pyigreja/cadastro/relatorios/relatorios.html"))),
    re_path(r'^visitante/', IncluirVisitante.as_view(), name='incluirvisitante'),
]

