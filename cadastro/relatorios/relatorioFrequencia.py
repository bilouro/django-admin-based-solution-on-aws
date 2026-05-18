import calendar
from django import forms
from django.db.models.query_utils import Q
from django.shortcuts import render
from django.template.context import RequestContext
from django.utils import timezone
from django.views.generic.edit import FormView
from cadastro.models import *

from django.contrib.admin import widgets

class RelatorioFrequencia(FormView):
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
        mes_inicial = forms.ChoiceField(required=True, choices=MESES_DO_ANO, initial=month-2)
        mes_final = forms.ChoiceField(required=True, choices=MESES_DO_ANO, initial=month-1)
        ano = forms.IntegerField(required=True, initial=timezone.datetime.now().year)
        # todo:tirar magic "CLASSE"
        imprime_filtro = forms.BooleanField(initial=False, required=False)

    template_name = 'pyigreja/cadastro/relatorios/relatoriofrequenciafiltro.html'
    form_class = BuscaForm
    #success_url = '/cadastro/relatorio/funcionario/resultado'

    def form_valid(self, form):
        """
        = para cada grupo
        =   busca os participantes existentes inicio menor ou igual que meus filtro.inicial && (es.final nulo ou maior ou igual ao filtro.final)
        =   pegar todos os diários do período dakele grupo (qtd de aulas)
        =   para cada aluno pegar as presencas dos diários da mao

        jovens <qtd_diarios>
        fulano <qtd_presencas>
        beltrano <qtd_presencas>
         soma <qtd_presencas> / qtd_diarios * alunos
        qtd presenças visitantes membros <qtd_presen>
        qtd presenças visitantes diferentes não membros <qtd_presen>

        grupo  (qtd_diarios, qtd_matriculados, qtd_vis_membro, qtd_vis_n_me, [(partipante, presencas, percentual(presenca/diario)), diario*matriculados, somatorio_geral_presencas, percentual(presenca/diario), (visitantes_membros), (visitantes_nao_membros), (diarios)]
        """
        ano = form.cleaned_data['ano']
        mes_inicial = int(form.cleaned_data['mes_inicial'])
        mes_final = int(form.cleaned_data['mes_final'])
        data_inicio = datetime.date(ano, mes_inicial, 1)
        data_fim = datetime.date(ano, mes_final, calendar.monthrange(ano, mes_final)[1])

        object_list = {}

        grupos = Grupo.objects.filter(id__in=form.cleaned_data['classes'])
        for grupo in grupos:
            resumo_grupo=[]
            somatorio_presencas=0
            lista_resumo_presenca=[]
            titulo_resumo_presenca=[]

            #participantes deste grupo
            #com data de entrada no grupo antes da data fim(filtro)
            #com data de saida do grupo depois da data inicio(filtro) ou membros que ainda nao sairam do grupo
            participantes = ParticipanteGrupo.objects.filter(grupo=grupo).filter(data_entrada__lte=data_fim).filter(Q(data_saida__isnull=True) | Q(data_saida__gte=data_inicio))
            diarios = Diario.objects.filter(grupo=grupo).filter(data__gte=data_inicio).filter(data__lte=data_fim).order_by('data')
            if diarios == None or diarios.count() == 0:
                continue

            titulo_resumo_presenca.append("Participante")
            print(diarios.count())
            for diario in diarios:
                titulo_resumo_presenca.append(diario.data.strftime("%-d/%-m"))

            visitantes_membros = PresenteVisitante.objects.filter(diario__in=diarios).filter(Q(visitante__situacao=Pessoa.SITUACAO_MEMBRO_COMUNGANTE) | Q(visitante__situacao=Pessoa.SITUACAO_MEMBRO_COMUNGANTE_ROL_APARTE) | Q(visitante__situacao=Pessoa.SITUACAO_MEMBRO_NAO_COMUNGANTE))
            visitantes_nao_membros = PresenteVisitante.objects.filter(diario__in=diarios).filter(Q(visitante__situacao=Pessoa.SITUACAO_VISITANTE) | Q(visitante__situacao=Pessoa.SITUACAO_DEMITIDO))
            resumo_grupo.append( diarios.count() ) #0
            resumo_grupo.append( participantes.count() ) #1
            resumo_grupo.append( visitantes_membros.count() ) #2
            resumo_grupo.append( visitantes_nao_membros.count() ) #3
            resumo_participante=[]
            for participante in participantes:
                presencas = Presente.objects.filter(participante_grupo=participante).filter(diario__in=diarios)
                presenca_count = presencas.count()

                resumo_presenca=[]
                resumo_presenca.append(participante.pessoa.nome)
                for diario in diarios:
                    lista_presencas_no_dia = Presente.objects.filter(diario=diario).filter(participante_grupo=participante)
                    resumo_presenca.append("X" if lista_presencas_no_dia.count() > 0 else " ")
                lista_resumo_presenca.append(resumo_presenca)

                somatorio_presencas += presenca_count
                resumo_participante.append((participante, presenca_count, ((presenca_count*1.0)/diarios.count())*100))
            resumo_grupo.append( resumo_participante ) #4
            resumo_grupo.append( diarios.count() * participantes.count() ) #5
            resumo_grupo.append( somatorio_presencas ) #6
            resumo_grupo.append( ((somatorio_presencas*1.0) / (diarios.count() * participantes.count())) * 100 ) #7
            resumo_grupo.append( visitantes_membros ) #8
            resumo_grupo.append( visitantes_nao_membros ) #9
            resumo_grupo.append( diarios ) #10
            resumo_grupo.append( titulo_resumo_presenca ) #11
            resumo_grupo.append( lista_resumo_presenca ) #11



            object_list[grupo]=resumo_grupo

        #todo: processa as frequencias a partir do retorno

        #chama o template resultado enviando o form, a lista_final,
        # a data atual e a informacao se imprime ou nao o form
        return render(self.request, 'pyigreja/cadastro/relatorios/relatoriofrequenciaresultado.html', {
            'form': form,
            'object_list':object_list,
            'now': timezone.datetime.now(),
            'filtro': {"ano":ano, "mes_inicial":RelatorioFrequencia.BuscaForm.MESES_DO_ANO[mes_inicial-1][1], "mes_final":RelatorioFrequencia.BuscaForm.MESES_DO_ANO[mes_final-1][1], "classes":", ".join([c.nome for c in grupos]) },
            'imprime_filtro': form.cleaned_data['imprime_filtro']
        })
