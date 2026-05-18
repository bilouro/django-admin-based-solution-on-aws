import calendar
from django import forms
from django.db.models.query_utils import Q
from django.views.generic.edit import FormView
from cadastro.models import *
from django.shortcuts import redirect
from datetime import date, timedelta

def allsundays(year, month):
   d = date(year, month, 1)
   d += timedelta(days = 6 - d.weekday())
   while d.year == year and d.month == month:
      yield d
      d += timedelta(days = 7)

class DiarioAdicionaAlunos(FormView):
    class BuscaForm(forms.Form):
        MESES_DO_ANO = (
                (1, 'Janeiro'),
                (2, 'Fevereiro'),
                (3, 'Marco'),
                (4, 'Abril'),
                (5, 'Maio'),
                (6, 'Junho'),
                (7, 'Julho'),
                (8, 'Agosto'),
                (9, 'Setembro'),
                (10, 'Outubro'),
                (11, 'Novembro'),
                (12, 'Dezembro'),
            )
        classe_list = Grupo.objects.filter(tipo_grupo__exact="CLASSE")
        classes = forms.ModelMultipleChoiceField(required=True, queryset=classe_list, initial=classe_list)
        month = timezone.datetime.now().month
        mes = forms.ChoiceField(required=True, choices=MESES_DO_ANO, initial=month)
        ano = forms.IntegerField(required=True, initial=timezone.datetime.now().year)

    template_name = 'pyigreja/cadastro/diario/diarioAdicionafiltro.html'
    form_class = BuscaForm

    def form_valid(self, form):
        """
        """
        ano = form.cleaned_data['ano']
        mes = int(form.cleaned_data['mes'])
        data_inicio = datetime.date(ano, mes, 1)
        data_fim = datetime.date(ano, mes, calendar.monthrange(ano, mes)[1])

        grupos = Grupo.objects.filter(id__in=form.cleaned_data['classes'])

        #para cada grupo
        for grupo in grupos:
            #para cada domingo do mes
            for domingo in reversed(list(allsundays(ano, mes))):

                #verique se jah existe diario para o dia,
                #se houver nao faz nada
                lista_diarios_para_o_dia_e_grupo = Diario.objects.filter(grupo=grupo).filter(data=domingo)
                if lista_diarios_para_o_dia_e_grupo.count() > 0:
                    continue

                diario = Diario()
                diario.data = domingo
                diario.pauta = ""
                diario.grupo = grupo
                diario.save()

                #pessoas com saida depois do inicio do mês ou nulas
                #pessoas com entrada antes do fim do mês
                participantegrupo_list = ParticipanteGrupo.objects.filter(grupo=grupo).filter(data_entrada__lte=data_fim).filter(Q(data_saida__isnull=True) | Q(data_saida__gte=data_inicio))
                for participantegrupo in participantegrupo_list:
                    presenca = Presente()
                    presenca.diario = diario
                    presenca.participante_grupo = participantegrupo
                    presenca.save()

        return redirect("/admin/cadastro/diario/?data__month={}&data__year={}".format(mes,ano))
