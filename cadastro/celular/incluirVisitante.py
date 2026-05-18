import calendar
from django import forms
from django.db.models.query_utils import Q
from django.shortcuts import render
from django.utils import timezone
from django.views.generic.edit import FormView
from cadastro.models import *

from django.contrib.admin import widgets

class IncluirVisitante(FormView):

    class IncluirVisitanteForm(forms.Form):
        nome = forms.CharField(required=True, max_length="100", initial="")
        sexo = forms.ChoiceField(required=True, choices=SEXO)
        celular = forms.CharField(required=False, initial="")
        nascimento = forms.DateField(required=False, initial="")

    template_name = 'pyigreja/cadastro/celular/incluirVisitante.html'
    form_class = IncluirVisitanteForm
    #success_url = '/cadastro/relatorio/funcionario/resultado'

    def form_valid(self, form):
        """
        salva o visitante
        """
        visitante = Pessoa()
        visitante.nome = form.cleaned_data['nome']
        visitante.sexo = form.cleaned_data['sexo']
        visitante.celular = form.cleaned_data['celular']
        visitante.data_nascimento = form.cleaned_data['nascimento']
        visitante.situacao = Pessoa.SITUACAO_VISITANTE
        visitante.data_primeira_visita = timezone.datetime.today()
        visitante.save()

        #envia para tela de sucesso
        return render(self.request, 'pyigreja/cadastro/celular/incluirVisitanteSucesso.html', {
            'form': IncluirVisitante.IncluirVisitanteForm(),
            'visitante':visitante,
        })
