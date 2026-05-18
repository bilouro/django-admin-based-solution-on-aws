from django.contrib.admin import SimpleListFilter
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.contrib import admin
import datetime
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from django_admin_listfilter_dropdown.filters import ChoiceDropdownFilter, RelatedDropdownFilter
from import_export import fields, resources
from import_export.admin import ExportMixin
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

DROPDOWN_TEMPLATE = "django_admin_listfilter_dropdown/dropdown_filter.html"
from cadastro.models import Pessoa
from cadastro.models import ParticipanteGrupo, Grupo
from cadastro.models import Diario, Presente, PresenteVisitante
from django.db.models import Q
from cadastro.models import Ata, ProfissaoFe
from cadastro.models import Batismo, EntradaPorJurisdicao, EntradaPorTransferencia
from cadastro.models import Disciplina, InclusaoRolSeparado, BaixaPorTransferencia, BaixaPorJurisdicao
from cadastro.models import BaixaPorPedido, BaixaPorMaioridadeSemPrefessarFe, BaixaPorFalecimento
from cadastro.models import BaixaPorAusencia, BaixaPorDisciplina
from cadastro.models import Restauracao
from cadastro.models import AtaAssembleia, Ordenacao
from cadastro.models import Familia, FamiliaFilho
from cadastro.models import GrupoFamiliar, GrupoFamiliarPessoa

def _ata_str(ata):
    if not ata:
        return ""
    return "Ata {} ({})".format(ata.numero, ata.data.strftime("%d/%m/%y"))


def _join(items, formatter):
    return "; ".join(formatter(i) for i in items if i is not None)


def _one(obj, attr, formatter):
    try:
        target = getattr(obj, attr)
    except ObjectDoesNotExist:
        return ""
    return formatter(target) if target else ""


def _fmt_batismo(b):
    parts = []
    if b.data_ato_publico:
        parts.append("Ato {}".format(b.data_ato_publico.strftime("%d/%m/%y")))
    if b.ata_formalizacao:
        parts.append(_ata_str(b.ata_formalizacao))
    if b.pastor:
        parts.append("Pastor: {}".format(b.pastor))
    if b.igreja:
        parts.append("Igreja: {}".format(b.igreja))
    return ", ".join(parts) or "(sem detalhes)"


def _fmt_profissao(p):
    parts = []
    if p.data_ato_publico:
        parts.append("Ato {}".format(p.data_ato_publico.strftime("%d/%m/%y")))
    if p.ata_formalizacao:
        parts.append("Conselho: {}".format(_ata_str(p.ata_formalizacao)))
    if p.ata_exame:
        parts.append("Exame: {}".format(_ata_str(p.ata_exame)))
    if p.pastor:
        parts.append("Pastor: {}".format(p.pastor))
    if p.igreja:
        parts.append("Igreja: {}".format(p.igreja))
    return ", ".join(parts) or "(sem detalhes)"


def _fmt_entrada(e, igreja_label="Origem"):
    parts = [_ata_str(e.ata_formalizacao)] if e.ata_formalizacao else []
    if getattr(e, "igreja", None):
        parts.append("{}: {}".format(igreja_label, e.igreja))
    return ", ".join(parts) or "(sem detalhes)"


def _fmt_baixa(b, igreja_label="Destino"):
    return _fmt_entrada(b, igreja_label=igreja_label)


def _fmt_disciplina(d):
    parts = [d.get_tipo_disciplina_display()]
    if d.tempo_afastamento:
        parts.append(d.get_tempo_afastamento_display())
    if d.ata_formalizacao:
        parts.append(_ata_str(d.ata_formalizacao))
    return ", ".join(parts)


def _fmt_inclusao(i):
    return _ata_str(i.ata_formalizacao) or "(sem ata)"


def _fmt_baixa_simples(b):
    return _ata_str(b.ata_formalizacao) or "(sem ata)"


def _fmt_baixa_ausencia(b):
    parts = [_ata_str(b.ata_formalizacao)] if b.ata_formalizacao else []
    if b.referencia_inclusao_rol_separado and b.referencia_inclusao_rol_separado.ata_formalizacao:
        parts.append("Ref Rol Sep: {}".format(_ata_str(b.referencia_inclusao_rol_separado.ata_formalizacao)))
    return ", ".join(parts) or "(sem detalhes)"


def _fmt_baixa_disciplina(b):
    parts = [_ata_str(b.ata_formalizacao)] if b.ata_formalizacao else []
    if b.referencia_disciplina:
        parts.append("Ref: {}".format(_fmt_disciplina(b.referencia_disciplina)))
    return ", ".join(parts) or "(sem detalhes)"


def _fmt_restauracao(r):
    parts = [_ata_str(r.ata_formalizacao)] if r.ata_formalizacao else []
    if r.referencia_disciplina:
        parts.append("Ref: {}".format(_fmt_disciplina(r.referencia_disciplina)))
    return ", ".join(parts) or "(sem detalhes)"


def _fmt_ordenacao(o):
    parts = [o.get_oficio_display()]
    if o.data_ordenacao:
        parts.append("Ord {}".format(o.data_ordenacao.strftime("%d/%m/%y")))
    if o.ata_formalizacao:
        parts.append("Conselho: {}".format(_ata_str(o.ata_formalizacao)))
    if o.ata_assembleia:
        parts.append("Assembleia: {}".format(_ata_str(o.ata_assembleia)))
    if o.ata_exoneracao:
        parts.append("Exoneração: {}".format(_ata_str(o.ata_exoneracao)))
    return ", ".join(parts)


def _fmt_grupofamiliar_pessoa(gp):
    parts = [str(gp.pessoa)] if gp.pessoa_id else []
    if gp.observacao:
        parts.append("obs: {}".format(gp.observacao))
    return " | ".join(parts) or "(sem detalhes)"


def _fmt_familia_filho(f):
    return str(f.filho) if f.filho_id else "(sem filho)"


def _fmt_participante_grupo(p):
    parts = [str(p.pessoa)] if p.pessoa_id else []
    if p.data_entrada:
        parts.append("entrada {}".format(p.data_entrada.strftime("%d/%m/%y")))
    if p.data_saida:
        parts.append("saída {}".format(p.data_saida.strftime("%d/%m/%y")))
    return " | ".join(parts) or "(sem detalhes)"


def _fmt_presente(p):
    if p.participante_grupo_id:
        return str(p.participante_grupo)
    return "(sem participante)"


def _fmt_presente_visitante(p):
    return str(p.visitante) if p.visitante_id else "(sem visitante)"


# ====================================================================
# Auditoria Completa — agregador de historico do registro principal +
# todos os modelos filhos (HistoricalRecords).
# ====================================================================

_AUDIT_TYPE_LABELS = {"+": ("Adicionado", "added"), "~": ("Modificado", "changed"), "-": ("Removido", "deleted")}
_AUDIT_HIDDEN_FIELDS = {"history_id", "history_date", "history_user_id", "history_type", "history_change_reason"}


def _audit_fmt_value(record, field_name, raw):
    """Formata um valor de campo: usa get_<field>_display, FK __str__ ou raw."""
    if raw is None or raw == "":
        return "—"
    disp = getattr(record, "get_{}_display".format(field_name), None)
    if callable(disp):
        try:
            val = disp()
            if val is not None and str(val) != str(raw):
                return str(val)
        except Exception:
            pass
    if hasattr(raw, "_meta") and hasattr(raw, "pk"):
        return str(raw)
    try:
        field_obj = record._meta.get_field(field_name)
        if field_obj.is_relation and field_obj.related_model is not None:
            try:
                return str(field_obj.related_model.objects.get(pk=raw))
            except field_obj.related_model.DoesNotExist:
                return "#{} (deletado)".format(raw)
            except (TypeError, ValueError):
                pass
    except Exception:
        pass
    return str(raw)


def _audit_describe(h, formatter):
    """Resumo do evento. +/- usa formatter; ~ computa diff campo-a-campo."""
    if h.history_type in ("+", "-"):
        if formatter is None:
            return "(snapshot)"
        try:
            return formatter(h)
        except Exception:
            return "(detalhes indisponíveis)"
    try:
        prev = h.prev_record
    except Exception:
        prev = None
    if prev is None:
        return "modificado (sem revisão anterior)"
    try:
        delta = h.diff_against(prev)
    except Exception:
        return "modificado"
    parts = []
    for change in delta.changes:
        if change.field in _AUDIT_HIDDEN_FIELDS:
            continue
        old = _audit_fmt_value(prev, change.field, change.old)
        new = _audit_fmt_value(h, change.field, change.new)
        parts.append("{}: {} → {}".format(change.field, old, new))
    return "\n".join(parts) if parts else "modificado (sem campos rastreáveis diferentes)"


class AuditoriaMixin:
    """Adiciona view '/auditoria/' que agrega historico do registro
    principal + N modelos filhos. Cada admin que usar declara `audit_children`
    e opcionalmente `audit_self_formatter` / `audit_self_label`.
    """
    audit_children = []
    audit_self_label = None
    audit_self_formatter = None

    change_form_template = "admin/cadastro/_change_form_with_audit.html"

    def get_urls(self):
        from django.urls import path
        opts = self.model._meta
        return [
            path(
                "<int:object_id>/auditoria/",
                self.admin_site.admin_view(self.auditoria_view),
                name="{}_{}_auditoria".format(opts.app_label, opts.model_name),
            ),
        ] + super().get_urls()

    def change_view(self, request, object_id, form_url="", extra_context=None):
        from django.urls import reverse, NoReverseMatch
        extra_context = extra_context or {}
        opts = self.model._meta
        try:
            extra_context["audit_url"] = reverse(
                "admin:{}_{}_auditoria".format(opts.app_label, opts.model_name),
                args=[object_id],
            )
        except NoReverseMatch:
            pass
        return super().change_view(request, object_id, form_url, extra_context)

    def auditoria_view(self, request, object_id):
        from django.shortcuts import get_object_or_404
        from django.template.response import TemplateResponse
        from django.urls import reverse, NoReverseMatch

        obj = get_object_or_404(self.model, pk=object_id)
        opts = self.model._meta
        timeline = []

        # Registro principal
        for h in obj.history.all():
            label, css = _AUDIT_TYPE_LABELS.get(h.history_type, (h.history_type, ""))
            timeline.append({
                "date": h.history_date,
                "user": h.history_user,
                "type_label": label,
                "type_css": css,
                "model": self.audit_self_label or opts.verbose_name.title(),
                "summary": _audit_describe(h, self.audit_self_formatter),
            })

        # Filhos. Cada config eh tupla com 5 elementos (label, hist_model,
        # fk_field, formatter, url_name) ou 6 (mesmo + record_labeller callable
        # custom — por default usa str(h.instance) que evita o sufixo "as of ..."
        # adicionado pelo __str__ do simple-history).
        for child_config in self.audit_children:
            if len(child_config) == 6:
                label, hist_model, fk_field, formatter, url_name, record_labeller = child_config
            else:
                label, hist_model, fk_field, formatter, url_name = child_config
                record_labeller = None
            for h in hist_model.objects.filter(**{fk_field: object_id}):
                tlabel, css = _AUDIT_TYPE_LABELS.get(h.history_type, (h.history_type, ""))
                try:
                    if record_labeller is not None:
                        record_label = record_labeller(h)
                    else:
                        record_label = str(h.instance)
                except Exception:
                    record_label = "#{}".format(h.id)
                timeline.append({
                    "date": h.history_date,
                    "user": h.history_user,
                    "type_label": tlabel,
                    "type_css": css,
                    "model": label,
                    "record_label": record_label,
                    "summary": _audit_describe(h, formatter),
                })

        timeline.sort(key=lambda x: x["date"], reverse=True)

        context = {
            **self.admin_site.each_context(request),
            "title": "Auditoria completa — {}".format(obj),
            "object": obj,
            "opts": opts,
            "timeline": timeline,
            "total": len(timeline),
            "back_url": reverse("admin:{}_{}_change".format(opts.app_label, opts.model_name), args=[object_id]),
        }
        return TemplateResponse(request, "admin/cadastro/_auditoria.html", context)


class PessoaResource(resources.ModelResource):
    batismo = fields.Field(column_name="batismo")
    profissoes_fe = fields.Field(column_name="profissoes_fe")
    entradas_transferencia = fields.Field(column_name="entradas_transferencia")
    entradas_jurisdicao = fields.Field(column_name="entradas_jurisdicao")
    disciplinas = fields.Field(column_name="disciplinas")
    inclusoes_rol_separado = fields.Field(column_name="inclusoes_rol_separado")
    baixas_transferencia = fields.Field(column_name="baixas_transferencia")
    baixas_jurisdicao = fields.Field(column_name="baixas_jurisdicao")
    baixas_pedido = fields.Field(column_name="baixas_pedido")
    baixa_maioridade_sem_profissao_fe = fields.Field(column_name="baixa_maioridade_sem_profissao_fe")
    baixa_falecimento = fields.Field(column_name="baixa_falecimento")
    baixas_ausencia = fields.Field(column_name="baixas_ausencia")
    baixas_disciplina = fields.Field(column_name="baixas_disciplina")
    restauracoes = fields.Field(column_name="restauracoes")
    ordenacoes = fields.Field(column_name="ordenacoes")

    class Meta:
        model = Pessoa

    def get_export_queryset(self, queryset=None):
        # Otimizacao: 1 Pessoa = ate 15 reverse lookups + 2 FK forward.
        # Sem isto vira N+1 (2000 pessoas x 15 sets = 30k queries).
        qs = super().get_export_queryset(queryset) if queryset is None else queryset
        return qs.select_related(
            "pai", "mae",
        ).prefetch_related(
            "profissaofe_set__ata_formalizacao",
            "profissaofe_set__ata_exame",
            "entradaportransferencia_set__ata_formalizacao",
            "entradaporjurisdicao_set__ata_formalizacao",
            "disciplina_set__ata_formalizacao",
            "inclusaorolseparado_set__ata_formalizacao",
            "baixaportransferencia_set__ata_formalizacao",
            "baixaporjurisdicao_set__ata_formalizacao",
            "baixaporpedido_set__ata_formalizacao",
            "baixaporausencia_set__ata_formalizacao",
            "baixaporausencia_set__referencia_inclusao_rol_separado__ata_formalizacao",
            "baixapordisciplina_set__ata_formalizacao",
            "baixapordisciplina_set__referencia_disciplina__ata_formalizacao",
            "restauracao_set__ata_formalizacao",
            "restauracao_set__referencia_disciplina__ata_formalizacao",
            "ordenacao_set__ata_formalizacao",
            "ordenacao_set__ata_assembleia",
            "ordenacao_set__ata_exoneracao",
            "batismo__ata_formalizacao",
            "baixapormaioridadesemprefessarfe__ata_formalizacao",
            "baixaporfalecimento__ata_formalizacao",
        )

    def dehydrate_pai(self, obj):
        return str(obj.pai) if obj.pai else ""

    def dehydrate_mae(self, obj):
        return str(obj.mae) if obj.mae else ""

    def dehydrate_batismo(self, obj):
        return _one(obj, "batismo", _fmt_batismo)

    def dehydrate_profissoes_fe(self, obj):
        return _join(obj.profissaofe_set.all(), _fmt_profissao)

    def dehydrate_entradas_transferencia(self, obj):
        return _join(obj.entradaportransferencia_set.all(), _fmt_entrada)

    def dehydrate_entradas_jurisdicao(self, obj):
        return _join(obj.entradaporjurisdicao_set.all(), _fmt_entrada)

    def dehydrate_disciplinas(self, obj):
        return _join(obj.disciplina_set.all(), _fmt_disciplina)

    def dehydrate_inclusoes_rol_separado(self, obj):
        return _join(obj.inclusaorolseparado_set.all(), _fmt_inclusao)

    def dehydrate_baixas_transferencia(self, obj):
        return _join(obj.baixaportransferencia_set.all(), _fmt_baixa)

    def dehydrate_baixas_jurisdicao(self, obj):
        return _join(obj.baixaporjurisdicao_set.all(), _fmt_baixa)

    def dehydrate_baixas_pedido(self, obj):
        return _join(obj.baixaporpedido_set.all(), _fmt_baixa_simples)

    def dehydrate_baixa_maioridade_sem_profissao_fe(self, obj):
        return _one(obj, "baixapormaioridadesemprefessarfe", _fmt_baixa_simples)

    def dehydrate_baixa_falecimento(self, obj):
        return _one(obj, "baixaporfalecimento", _fmt_baixa_simples)

    def dehydrate_baixas_ausencia(self, obj):
        return _join(obj.baixaporausencia_set.all(), _fmt_baixa_ausencia)

    def dehydrate_baixas_disciplina(self, obj):
        return _join(obj.baixapordisciplina_set.all(), _fmt_baixa_disciplina)

    def dehydrate_restauracoes(self, obj):
        return _join(obj.restauracao_set.all(), _fmt_restauracao)

    def dehydrate_ordenacoes(self, obj):
        return _join(obj.ordenacao_set.all(), _fmt_ordenacao)


class GrupoFamiliarResource(resources.ModelResource):
    class Meta:
        model = GrupoFamiliar

    def dehydrate_responsavel(self, obj):
        return str(obj.responsavel) if obj.responsavel else ""


class GrupoResource(resources.ModelResource):
    class Meta:
        model = Grupo

    def dehydrate_professor(self, obj):
        return str(obj.professor) if obj.professor else ""


class DiarioResource(resources.ModelResource):
    class Meta:
        model = Diario

    def dehydrate_grupo(self, obj):
        return str(obj.grupo) if obj.grupo else ""


class OrdenacaoResource(resources.ModelResource):
    class Meta:
        model = Ordenacao

    def dehydrate_membro(self, obj):
        return str(obj.membro) if obj.membro else ""

    def dehydrate_ata_formalizacao(self, obj):
        return str(obj.ata_formalizacao) if obj.ata_formalizacao else ""

    def dehydrate_ata_assembleia(self, obj):
        return str(obj.ata_assembleia) if obj.ata_assembleia else ""

    def dehydrate_ata_exoneracao(self, obj):
        return str(obj.ata_exoneracao) if obj.ata_exoneracao else ""


class ResponsavelFilter(SimpleListFilter):
    title = _('Responsavel')
    parameter_name = 'responsavel'
    template = DROPDOWN_TEMPLATE
    def lookups(self, request, model_admin):
        tuplas = [ (p.id, p.nome) for p in Pessoa.objects.filter(id__in=Familia.objects.values_list('responsavel').distinct())  ]
        return  [(0,"Nenhum")] + tuplas

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset
        elif self.value() == "0": # NENHUM=0 FAMILIAS SEM RESPONSAVEL DEFINIDO. VIDE: METODO LOOKUPS
            return queryset.filter( responsavel__isnull=True )
        else:
            return queryset.filter( responsavel_id=self.value() )


class MaiorIdadeListFilter(SimpleListFilter):
    title = _('Maior de Idade')
    parameter_name = 'maior_idade'
    def lookups(self, request, model_admin):
        return (("S", 'Sim'),
                 ("N",'Não'))

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset

        today=timezone.datetime.today()
        years18= datetime.timedelta(days=365.25*18)

        if self.value() == "S":
            return queryset.filter(data_nascimento__lte=today-years18)
        else:
            return queryset

class PrimeiraVisitaListFilter(SimpleListFilter):
    title = _('Primeira Visita')
    parameter_name = 'primeira_visita'
    def lookups(self, request, model_admin):
        return (
            (1, '1 Semana'),
            (2, '2 Semanas'),
            (3, '3 Semanas'),
            (4, '1 Mês'),
            (8, '2 Meses'),
            (13, '3 Meses'),
            (26, '6 Meses'),
            (52, '1 Ano'),
            )

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset

        today=timezone.datetime.today()
        qtd_semanas_escolhido = int(self.value())
        timedelta_semanas_escolhildo = datetime.timedelta(days=qtd_semanas_escolhido*7)
        buscar_datas_maiores_que_essa=today-timedelta_semanas_escolhildo
        retorno = queryset.filter(data_primeira_visita__gte=buscar_datas_maiores_que_essa)
        #debug
        return retorno

class ContatoFeitoVisitanteListFilter(SimpleListFilter):
    title = _('Contato pos visita realizado')
    parameter_name = 'visitante_contato_feito'
    def lookups(self, request, model_admin):
        return (("S", 'Sim'),
                 ("N",'Não'))

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset

        if self.value() == "S":
            return queryset.filter(ligacao_pos_visita_feita=True)
        else:
            return queryset.filter(Q(ligacao_pos_visita_feita=False) | Q(ligacao_pos_visita_feita__isnull=True))

class GrupoFamiliaFilter(SimpleListFilter):
    title = _('Grupo Familiar')
    parameter_name = 'grupofamilia'
    template = DROPDOWN_TEMPLATE

    def lookups(self, request, model_admin):
        return [ (f.id, f.nome) for f in GrupoFamiliar.objects.all()]

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset

        gf = GrupoFamiliar.objects.get(id=self.value())

        return queryset.filter( id__in=[ f.pessoa.id for f in gf.grupofamiliarpessoa_familia.all() ])


class FalecidoListFilter(SimpleListFilter):
    title = _('Falecido')
    parameter_name = 'estado_civil'
    def lookups(self, request, model_admin):
        return (("S", 'Sim'),
                 ("N",'Não'))

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset

        if self.value() == "S":
            return queryset.filter(estado_civil__exact='Falecido')
        else:
            return queryset.filter(estado_civil__in=('Solteiro', 'Casado', 'Divorciado','Viúvo'))

class ComRolListFilter(SimpleListFilter):
    title = _('Com Rol')
    parameter_name = 'com_rol'
    def lookups(self, request, model_admin):
        return (("S", 'Sim'),
                 ("N",'Não'))

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset
        if self.value() == "S":
            return queryset.filter(numero_definitivo_rol__isnull=False)
        else:
            return queryset.filter(numero_definitivo_rol__isnull=True)

class MesAniversarioListFilter(SimpleListFilter):
    title = _('Mes Aniversario')
    parameter_name = 'data_nascimento'
    template = DROPDOWN_TEMPLATE
    def lookups(self, request, model_admin):
        return ((1, 'Janeiro') ,
                 (2,'Fevereiro'),
                 (3,'Março'),
                 (4,'Abril'),
                 (5,'Maio'),
                 (6,'Junho'),
                 (7,'Julho'),
                 (8,'Agosto'),
                 (9,'Setembro'),
                 (10,'Outubro'),
                 (11,'Novembro'),
                 (12,'Dezembro'))

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset

        return queryset.filter(data_nascimento__month=self.value())


class ProfissaoFeInline(admin.TabularInline):
    model = ProfissaoFe
    extra = 0
    autocomplete_fields = ["ata_formalizacao", "ata_exame"]
class BatismoInline(admin.TabularInline):
    model = Batismo
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class EntradaPorTransferenciaInline(admin.TabularInline):
    model = EntradaPorTransferencia
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class EntradaPorJurisdicaoInline(admin.TabularInline):
    model = EntradaPorJurisdicao
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class DisciplinaInline(admin.TabularInline):
    model = Disciplina
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class InclusaoRolSeparadoInline(admin.TabularInline):
    model = InclusaoRolSeparado
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class BaixaPorTransferenciaInline(admin.TabularInline):
    model = BaixaPorTransferencia
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class BaixaPorJurisdicaoInline(admin.TabularInline):
    model = BaixaPorJurisdicao
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class BaixaPorPedidoInline(admin.TabularInline):
    model = BaixaPorPedido
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class BaixaPorMaioridadeSemPrefessarFeInline(admin.TabularInline):
    model = BaixaPorMaioridadeSemPrefessarFe
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class BaixaPorFalecimentoInline(admin.TabularInline):
    model = BaixaPorFalecimento
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
class OrdenacaoInline(admin.TabularInline):
    model = Ordenacao
    extra = 0
    autocomplete_fields = ["ata_formalizacao", "ata_assembleia", "ata_exoneracao"]
class BaixaPorAusenciaInline(admin.TabularInline):
    model = BaixaPorAusencia
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):

        field = super().formfield_for_foreignkey(db_field, request, **kwargs)

        if db_field.name == 'referencia_inclusao_rol_separado':
            if request._obj_ is not None:
                field.queryset = field.queryset.filter(membro__exact = request._obj_)
            else:
                field.queryset = field.queryset.none()

        return field
class RestauracaoInline(admin.TabularInline):
    model = Restauracao
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]
    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):

        field = super().formfield_for_foreignkey(db_field, request, **kwargs)

        if db_field.name == 'referencia_disciplina':
            if request._obj_ is not None:
                field.queryset = field.queryset.filter(membro__exact = request._obj_).filter(tipo_disciplina__in = [Disciplina.DISCIPLINA_EXCLUSAO, Disciplina.DISCIPLINA_AFASTAMENTO, Disciplina.DISCIPLINA_DEPOSICAO])
            else:
                field.queryset = field.queryset.none()

        return field


class BaixaPorDisciplinaInline(admin.TabularInline):
    model = BaixaPorDisciplina
    extra = 0
    autocomplete_fields = ["ata_formalizacao"]

    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):

        field = super().formfield_for_foreignkey(db_field, request, **kwargs)

        if db_field.name == 'referencia_disciplina':
            if request._obj_ is not None:
                field.queryset = field.queryset.filter(membro__exact = request._obj_).filter(tipo_disciplina__exact = Disciplina.DISCIPLINA_EXCLUSAO)
            else:
                field.queryset = field.queryset.none()

        return field


def _fmt_pessoa_self(h):
    return "{} | situação: {}".format(h.nome, h.get_situacao_display())


@admin.register(Pessoa)
class PessoaAdmin(AuditoriaMixin, ExportMixin, SimpleHistoryAdmin):
    resource_classes = [PessoaResource]
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    autocomplete_fields = ["pai", "mae"]
    audit_self_label = "Pessoa"
    audit_self_formatter = staticmethod(_fmt_pessoa_self)
    audit_children = [
        ("Batismo", Batismo.history.model, "membro_id", _fmt_batismo, "admin:cadastro_batismo_change"),
        ("Profissão de Fé", ProfissaoFe.history.model, "membro_id", _fmt_profissao, "admin:cadastro_profissaofe_change"),
        ("Entrada por Transferência", EntradaPorTransferencia.history.model, "membro_id", _fmt_entrada, "admin:cadastro_entradaportransferencia_change"),
        ("Entrada por Jurisdição", EntradaPorJurisdicao.history.model, "membro_id", _fmt_entrada, "admin:cadastro_entradaporjurisdicao_change"),
        ("Disciplina", Disciplina.history.model, "membro_id", _fmt_disciplina, "admin:cadastro_disciplina_change"),
        ("Inclusão Rol Separado", InclusaoRolSeparado.history.model, "membro_id", _fmt_inclusao, "admin:cadastro_inclusaorolseparado_change"),
        ("Baixa por Transferência", BaixaPorTransferencia.history.model, "membro_id", _fmt_baixa, "admin:cadastro_baixaportransferencia_change"),
        ("Baixa por Jurisdição", BaixaPorJurisdicao.history.model, "membro_id", _fmt_baixa, "admin:cadastro_baixaporjurisdicao_change"),
        ("Baixa por Pedido", BaixaPorPedido.history.model, "membro_id", _fmt_baixa_simples, "admin:cadastro_baixaporpedido_change"),
        ("Baixa por Maioridade sem Profissão de Fé", BaixaPorMaioridadeSemPrefessarFe.history.model, "membro_id", _fmt_baixa_simples, "admin:cadastro_baixapormaioridadesemprefessarfe_change"),
        ("Baixa por Falecimento", BaixaPorFalecimento.history.model, "membro_id", _fmt_baixa_simples, "admin:cadastro_baixaporfalecimento_change"),
        ("Baixa por Ausência", BaixaPorAusencia.history.model, "membro_id", _fmt_baixa_ausencia, "admin:cadastro_baixaporausencia_change"),
        ("Baixa por Disciplina", BaixaPorDisciplina.history.model, "membro_id", _fmt_baixa_disciplina, "admin:cadastro_baixapordisciplina_change"),
        ("Restauração", Restauracao.history.model, "membro_id", _fmt_restauracao, "admin:cadastro_restauracao_change"),
        ("Ordenação", Ordenacao.history.model, "membro_id", _fmt_ordenacao, "admin:cadastro_ordenacao_change"),
    ]

    @admin.action(
        description="Marcar pessoas selecionadas como ativas"
    )
    def tornar_ativo(modeladmin, request, queryset):
        queryset.update(ativo=True)


    @admin.action(
        description="Marcar pessoas selecionadas como inativas"
    )
    def tornar_inativo(modeladmin, request, queryset):
        queryset.update(ativo=False)


    @admin.display(
        description='Grupo Familiar'
    )
    def grupofamiliar(self, obj):
        lista_grupofamiliapessoa = GrupoFamiliarPessoa.objects.filter(pessoa__id=obj.id)
        if len(lista_grupofamiliapessoa) > 0:
            gf = lista_grupofamiliapessoa[0].grupofamiliar
            return format_html("<a href='/admin/cadastro/grupofamiliar/{}/change/'>{}</a>", gf.id, gf.nome)
        return ""
    # def familia(self, obj):
    #     lista_familia = Familia.objects.filter(Q(marido__id=obj.id) | Q(esposa__id=obj.id))
    #     if lista_familia:
    #         return "<a href='/admin/cadastro/familia/%s'>%s</a>" % (lista_familia[0].id, lista_familia[0].nome)
    #
    #     lista_familiafilho = FamiliaFilho.objects.filter(Q(filho__id=obj.id))
    #     if lista_familiafilho:
    #         return "<a href='/admin/cadastro/familia/%s'>%s</a>" % (lista_familiafilho[0].familia.id, lista_familiafilho[0].familia.nome)
    #
    #     return ""
    # familia.allow_tags = True
    # familia.short_description = u'familia'

    @admin.display(
        description='idade',
        ordering='data_nascimento',
    )
    def idade2(self, obj):
        if obj.data_nascimento is None:
            return 0
        if obj.estado_civil == 'Falecido':
            return 0
        return int((datetime.date.today() - obj.data_nascimento).days / 365.25  )


    list_display = ('nome','numero_definitivo_rol','celular', 'telefones','email','data_nascimento','estado_civil','idade2', 'situacao', 'grupofamiliar')
    search_fields = ['nome','endereco','telefones','email', 'celular','bairro', 'estado', 'estado_nascimento', 'observacao','numero_definitivo_rol']
    list_filter = [('situacao', ChoiceDropdownFilter), ComRolListFilter, 'sexo', FalecidoListFilter, MaiorIdadeListFilter, GrupoFamiliaFilter, MesAniversarioListFilter, ('data_nascimento', DateRangeFilter)]
    #list_filter = ['situacao', 'sexo', FalecidoListFilter, MaiorIdadeListFilter, PrimeiraVisitaListFilter, ContatoFeitoVisitanteListFilter, GrupoFamiliaFilter, MesAniversarioListFilter]
    #actions = [tornar_ativo, tornar_inativo]
    inlines = [BatismoInline, ProfissaoFeInline, EntradaPorTransferenciaInline, EntradaPorJurisdicaoInline, DisciplinaInline, InclusaoRolSeparadoInline, BaixaPorTransferenciaInline, BaixaPorJurisdicaoInline, BaixaPorPedidoInline, BaixaPorMaioridadeSemPrefessarFeInline, BaixaPorFalecimentoInline, BaixaPorAusenciaInline, BaixaPorDisciplinaInline, RestauracaoInline, OrdenacaoInline]

    def get_form(self, request, obj=None, **kwargs):
        # just save obj reference for future processing in Inline
        request._obj_ = obj
        return super().get_form(request, obj, **kwargs)


class ResponsavelGrupoFamiliarFilter(SimpleListFilter):
    title = _('Responsavel')
    parameter_name = 'responsavel'
    template = DROPDOWN_TEMPLATE
    def lookups(self, request, model_admin):
        tuplas = [ (p.id, p.nome) for p in Pessoa.objects.filter(id__in=GrupoFamiliar.objects.values_list('responsavel').distinct())  ]
        return  [(0,"Nenhum")] + tuplas

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset
        elif self.value() == "0": # NENHUM=0 FAMILIAS SEM RESPONSAVEL DEFINIDO. VIDE: METODO LOOKUPS
            return queryset.filter( responsavel__isnull=True )
        else:
            return queryset.filter( responsavel_id=self.value() )


class GrupoFamiliarPessoaInline(admin.TabularInline):
    model = GrupoFamiliarPessoa
    extra = 1
    autocomplete_fields = ["pessoa"]

@admin.register(GrupoFamiliar)
class GrupoFamiliarAdmin(AuditoriaMixin, ExportMixin, SimpleHistoryAdmin):
    resource_classes = [GrupoFamiliarResource]
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    audit_self_label = "Grupo Familiar"
    audit_children = [
        ("Pessoa do Grupo", GrupoFamiliarPessoa.history.model, "grupofamiliar_id",
         _fmt_grupofamiliar_pessoa, "admin:cadastro_grupofamiliarpessoa_change",
         lambda h: str(h.pessoa) if h.pessoa_id else "(?)"),
    ]
    @admin.display(
        description='Pessoas'
    )
    def pessoas(self, obj):
        pessoas = ", ".join( [ f.pessoa.nome for f in GrupoFamiliarPessoa.objects.filter(grupofamiliar=obj) ] )
        return pessoas or "(nenhum)"


    list_display = ('nome', 'observacao', 'pessoas', 'responsavel', 'situacao')
    search_fields = ['nome', 'responsavel__nome', 'observacao']
    list_filter = ['situacao', ResponsavelGrupoFamiliarFilter]
    inlines = [GrupoFamiliarPessoaInline]

class FamiliaFilhoInline(admin.TabularInline):
    model = FamiliaFilho
    extra = 1
    autocomplete_fields = ["filho"]

class FamiliaAdmin(AuditoriaMixin, SimpleHistoryAdmin):
    show_facets = admin.ShowFacets.ALWAYS
    autocomplete_fields = ["marido", "esposa", "responsavel"]
    audit_self_label = "Família"
    audit_children = [
        ("Filho", FamiliaFilho.history.model, "familia_id",
         _fmt_familia_filho, "admin:cadastro_familiafilho_change",
         lambda h: str(h.filho) if h.filho_id else "(?)"),
    ]

    @admin.display(
        description='Filhos'
    )
    def filhos(self, obj):
        filhos = ", ".join( [ f.filho.nome for f in obj.familiafilho_familia.all() ] )
        return filhos or "(nenhum)"


    list_display = ('nome','marido', 'esposa', 'data_casamento', 'filhos', 'responsavel', 'situacao')
    search_fields = ['nome','marido__nome', 'esposa__nome', 'responsavel__nome']
    list_filter = ['situacao', ResponsavelFilter, ('data_casamento', DateRangeFilter)]
    inlines = [FamiliaFilhoInline]
    save_on_top = True

class ParticipanteGrupoInline(admin.TabularInline):
    model = ParticipanteGrupo
    extra = 5
    autocomplete_fields = ["pessoa"]

@admin.register(Grupo)
class GrupoAdmin(AuditoriaMixin, ExportMixin, SimpleHistoryAdmin):
    resource_classes = [GrupoResource]
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    autocomplete_fields = ["professor"]
    audit_self_label = "Grupo"
    audit_children = [
        ("Participante", ParticipanteGrupo.history.model, "grupo_id", _fmt_participante_grupo, "admin:cadastro_participantegrupo_change"),
    ]
    list_display = ('nome', 'professor', 'tipo_grupo')
    #date_hierarchy = 'data_nascimento'
    search_fields = ['tipo_grupo','nome', 'professor']
    list_filter = ['tipo_grupo']
    inlines = [ParticipanteGrupoInline]

class PresenteDiarioInline(admin.TabularInline):
    model = Presente
    extra = 0

    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):

        field = super().formfield_for_foreignkey(db_field, request, **kwargs)

        if db_field.name == 'participante_grupo':
            if request._obj_ is not None:
                field.queryset = field.queryset.filter(grupo__exact = request._obj_.grupo).filter(data_saida__isnull=True)
            else:
                field.queryset = field.queryset.none()

        return field

class PresenteVisitanteDiarioInline(admin.TabularInline):
    model = PresenteVisitante
    extra = 1
    autocomplete_fields = ["visitante"]

@admin.register(Diario)
class DiarioAdmin(AuditoriaMixin, ExportMixin, SimpleHistoryAdmin):
    resource_classes = [DiarioResource]
    change_list_template = "admin/cadastro/diario/change_list.html"
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    audit_self_label = "Diário"
    audit_children = [
        ("Presente", Presente.history.model, "diario_id", _fmt_presente, "admin:cadastro_presente_change"),
        ("Presente Visitante", PresenteVisitante.history.model, "diario_id", _fmt_presente_visitante, "admin:cadastro_presentevisitante_change"),
    ]
    fieldsets = (
        ('Diário', {
            'fields': (('grupo'), ('data'), ('pauta')),
        }),
     )
    list_display = ('grupo','pauta','data')
    search_fields = ['pauta','grupo__nome']
    list_filter = [('grupo', RelatedDropdownFilter), ('data', DateRangeFilter)]
    inlines = [PresenteDiarioInline, PresenteVisitanteDiarioInline]

    def get_form(self, request, obj=None, **kwargs):
        # just save obj reference for future processing in Inline
        request._obj_ = obj
        return super().get_form(request, obj, **kwargs)


@admin.register(Ata)
class AtaAdmin(ExportMixin, SimpleHistoryAdmin):
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    @admin.display(
        description='Anexo?',
        boolean=True,
    )
    def possui_arquivo(self, obj):
        return True if obj.arquivo else False

    @admin.display(description='Arquivo')
    def arquivo_link(self, obj):
        if not obj.arquivo:
            return '-'
        return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', obj.arquivo.url, obj.arquivo.name)

    list_display = ('numero','data', 'tags','possui_arquivo','arquivo_link')
    search_fields = ['numero','data', 'tags']
    list_filter = [('data', DateRangeFilter)]

@admin.register(AtaAssembleia)
class AtaAssembleiaAdmin(ExportMixin, SimpleHistoryAdmin):
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    @admin.display(
        description='Anexo?',
        boolean=True,
    )
    def possui_arquivo(self, obj):
        return True if obj.arquivo else False

    @admin.display(description='Arquivo')
    def arquivo_link(self, obj):
        if not obj.arquivo:
            return '-'
        return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', obj.arquivo.url, obj.arquivo.name)

    list_display = ('numero','data', 'tags', 'possui_arquivo','arquivo_link')
    search_fields = ['numero','data', 'tags']
    list_filter = [('data', DateRangeFilter)]

@admin.register(Ordenacao)
class OrdenacaoAdmin(ExportMixin, SimpleHistoryAdmin):
    resource_classes = [OrdenacaoResource]
    save_on_top = True
    show_facets = admin.ShowFacets.ALWAYS
    list_display = ('membro','oficio', 'ata_formalizacao', 'ata_assembleia', 'ata_exoneracao')
    search_fields = ['membro__nome']
    list_filter = ['oficio', ('data_ordenacao', DateRangeFilter)]

@admin.register(BaixaPorAusencia, BaixaPorDisciplina, BaixaPorFalecimento, BaixaPorJurisdicao, BaixaPorMaioridadeSemPrefessarFe, BaixaPorPedido, BaixaPorTransferencia, Batismo, Disciplina, EntradaPorJurisdicao, EntradaPorTransferencia, Familia, FamiliaFilho, GrupoFamiliarPessoa, InclusaoRolSeparado, ParticipanteGrupo, Presente, PresenteVisitante, ProfissaoFe, Restauracao)
class EscondeGenericoAdmin(SimpleHistoryAdmin):
    """Models acessiveis apenas como inline. Esconde do index do admin
    mas mantem a pagina de change/history (acessivel via pencil icon do inline)."""
    save_on_top = True

    def get_model_perms(self, request):
        # Dict vazio = some do admin index. URLs continuam funcionando.
        return {}


