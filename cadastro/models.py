import datetime
from django.utils import timezone

from django.core.validators import RegexValidator
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth.models import User
from simple_history.models import HistoricalRecords

# CEP brasileiro: 12345-678 ou 12345678
cep_validator = RegexValidator(
    regex=r"^\d{5}-?\d{3}$",
    message="CEP deve estar no formato 12345-678 ou 12345678",
)

# Celular brasileiro (DDD + 9 + 8 digitos), aceita: (21) 98088-3000, 21988883000,
# +55 21 98088-3000. Rejeita numeros estrangeiros (ex: +351 932 153 615).
celular_br_validator = RegexValidator(
    regex=r"^(\+?55\s?)?\(?\d{2}\)?[\s\-]?9\d{4}[\s\-]?\d{4}$",
    message="Celular deve ser brasileiro: (21) 98088-3000, 21988883000 ou +55 21 98088-3000",
)

# Enums (Dj 3+ TextChoices/IntegerChoices). Equivalente as tuplas legacy
# (ESTADOS, SEXO, etc.) que existiam em Dj1.8.


class EstadoUF(models.TextChoices):
    AC = "AC", "Acre"
    AL = "AL", "Alagoas"
    AM = "AM", "Amazonas"
    AP = "AP", "Amapá"
    BA = "BA", "Bahia"
    CE = "CE", "Ceará"
    DF = "DF", "Distrito Federal"
    ES = "ES", "Espírito Santo"
    GO = "GO", "Goiás"
    MA = "MA", "Maranhão"
    MT = "MT", "Mato Grosso"
    MS = "MS", "Mato Grosso do Sul"
    MG = "MG", "Minas Gerais"
    PA = "PA", "Pará"
    PB = "PB", "Paraíba"
    PR = "PR", "Paraná"
    PE = "PE", "Pernambuco"
    PI = "PI", "Piauí"
    RJ = "RJ", "Rio de Janeiro"
    RN = "RN", "Rio Grande do Norte"
    RO = "RO", "Rondônia"
    RS = "RS", "Rio Grande do Sul"
    RR = "RR", "Roraima"
    SC = "SC", "Santa Catarina"
    SE = "SE", "Sergipe"
    SP = "SP", "São Paulo"
    TO = "TO", "Tocantins"


class Sexo(models.TextChoices):
    MASCULINO = "M", "Masculino"
    FEMININO = "F", "Feminino"


class EstadoCivil(models.TextChoices):
    SOLTEIRO = "Solteiro", "Solteiro"
    CASADO = "Casado", "Casado"
    DIVORCIADO = "Divorciado", "Divorciado"
    VIUVO = "Viuvo", "Viúvo"
    FALECIDO = "Falecido", "Falecido"


class Escolaridade(models.TextChoices):
    FUNDAMENTAL_INCOMPLETO = "1i", "Ensino Fundamental incompleto"
    FUNDAMENTAL_COMPLETO = "1c", "Ensino Fundamental completo"
    MEDIO_INCOMPLETO = "2i", "Ensino Médio incompleto"
    MEDIO_COMPLETO = "2c", "Ensino Médio completo"
    SUPERIOR_INCOMPLETO = "3i", "Ensino Superior incompleto"
    SUPERIOR_COMPLETO = "3c", "Ensino Superior completo"
    POS_GRADUADO = "4c", "Pós-Graduado"


# Aliases legacy: scripts externos (importador.py, incluirVisitante.py, etc.)
# fazem `from cadastro.models import SEXO, ESTADOS, ...`. Mantidos pra compat.
SEXO = Sexo.choices
ESTADOS = EstadoUF.choices
ESTADO_CIVIL = EstadoCivil.choices
ESCOLARIDADE = Escolaridade.choices


class SituacaoPessoa(models.IntegerChoices):
    VISITANTE = 1, "Visitante"
    MEMBRO_NAO_COMUNGANTE = 2, "Membro não comungante"
    MEMBRO_COMUNGANTE = 3, "Membro comungante"
    MEMBRO_ROL_APARTE = 4, "Membro comungante Rol a Parte"
    DEMITIDO = 5, "Demitido"
    NAO_MEMBRO = 6, "Não membro"


class Pessoa(models.Model):
    """
    Classe com informacoes da pessoa
    """

    # Aliases legados pra compatibilidade com codigo antigo (filtros, admin actions, etc.)
    SITUACAO_VISITANTE = SituacaoPessoa.VISITANTE
    SITUACAO_MEMBRO_NAO_COMUNGANTE = SituacaoPessoa.MEMBRO_NAO_COMUNGANTE
    SITUACAO_MEMBRO_COMUNGANTE = SituacaoPessoa.MEMBRO_COMUNGANTE
    SITUACAO_MEMBRO_COMUNGANTE_ROL_APARTE = SituacaoPessoa.MEMBRO_ROL_APARTE
    SITUACAO_DEMITIDO = SituacaoPessoa.DEMITIDO
    SITUACAO_NAO_MEMBRO = SituacaoPessoa.NAO_MEMBRO
    SITUACAO = SituacaoPessoa.choices

    class Meta:
        verbose_name = 'Person'
        verbose_name_plural = 'People'
        ordering = ["nome"]

    nome = models.CharField(max_length=256)
    sexo = models.CharField(max_length=1, choices=Sexo.choices)
    estado_civil = models.CharField(max_length=50, null=True, blank=True, choices=EstadoCivil.choices)
    data_nascimento = models.DateField(null=True, blank=True)
    data_falecimento = models.DateField(null=True, blank=True)
    pai = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Pai", null=True, blank=True, related_name="pessoa_mae")
    mae = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Mãe", null=True, blank=True, related_name="pessoa_pai")

    telefones = models.CharField(max_length=150, null=True, blank=True)
    celular = models.CharField(max_length=20, null=True, blank=True, validators=[celular_br_validator])
    email = models.EmailField(null=True, blank=True)

    endereco = models.TextField(verbose_name="Endereço", null=True, blank=True)
    bairro = models.CharField(max_length=256, null=True, blank=True)
    cidade = models.CharField(max_length=256, null=True, blank=True)
    estado = models.CharField(max_length=2, null=True, blank=True, choices=EstadoUF.choices)
    cep = models.CharField(max_length=9, null=True, blank=True, validators=[cep_validator])

    cidade_nascimento = models.CharField(max_length=256, null=True, blank=True)
    estado_nascimento = models.CharField(max_length=2, null=True, blank=True, choices=EstadoUF.choices)

    escolaridade = models.CharField(max_length=2, null=True, blank=True, choices=Escolaridade.choices)
    profissao = models.CharField(verbose_name="Profissão", max_length=120, null=True, blank=True)
    numero_definitivo_rol = models.IntegerField(verbose_name="Rol", null=True, blank=True)
    data_primeira_visita = models.DateField(null=True, blank=True)
    ligacao_pos_visita_feita = models.BooleanField(verbose_name="Contato pós visita realizado?", blank=True)
    situacao = models.IntegerField(verbose_name="Situação", choices=SituacaoPessoa.choices)
    observacao = models.TextField(verbose_name="Observação", null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.nome


class SituacaoBinaria(models.IntegerChoices):
    INATIVA = 0, "Inativa"
    ATIVA = 1, "Ativa"


class Familia(models.Model):
    """
    Classe com informacoes da família
    """
    class Meta:
        verbose_name = 'Family'
        verbose_name_plural = 'Families'
        ordering = ['-situacao','nome']

    SITUACAO_ATIVA = SituacaoBinaria.ATIVA
    SITUACAO_INATIVA = SituacaoBinaria.INATIVA
    SITUACAO = SituacaoBinaria.choices

    nome = models.CharField(max_length=100)
    marido = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Marido", null=True, blank=True, related_name="familia_marido")
    esposa = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Esposa", null=True, blank=True, related_name="familia_esposa")
    data_casamento = models.DateField(null=True, blank=True)
    responsavel = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Responsável", null=True, blank=True, related_name="familia_responsavel")
    situacao = models.IntegerField(verbose_name="Situação", choices=SituacaoBinaria.choices, default=SituacaoBinaria.ATIVA)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.nome

class FamiliaFilho(models.Model):
    """
    Classe com informacoes dos filhos da familia
    """
    class Meta:
        verbose_name = 'Child'
        verbose_name_plural = 'Children'
        #ordering = ['-numero']

    familia = models.ForeignKey('Familia', on_delete=models.CASCADE, verbose_name="Familia", related_name="familiafilho_familia")
    filho = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Filho", related_name="familiafilho_filho")

    history = HistoricalRecords()

    def __str__(self):
        return "{} {}".format(self.familia.nome, self.filho.nome)

class GrupoFamiliar(models.Model):
    """
    Classe com informacoes da família
    """
    class Meta:
        verbose_name = 'Family Group'
        verbose_name_plural = 'Family Groups'
        ordering = ['-situacao','nome']

    SITUACAO_ATIVA = SituacaoBinaria.ATIVA
    SITUACAO_INATIVA = SituacaoBinaria.INATIVA
    SITUACAO = SituacaoBinaria.choices

    nome = models.CharField(max_length=100)
    observacao = models.TextField(verbose_name="Observação", null=True, blank=True)

    responsavel = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Responsável", null=True, blank=True, related_name="grupofamiliar_responsavel")
    situacao = models.IntegerField(verbose_name="Situação", choices=SituacaoBinaria.choices, default=SituacaoBinaria.ATIVA)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.nome

class GrupoFamiliarPessoa(models.Model):
    """
    Classe com informacoes das pessoas da familia
    """
    class Meta:
        verbose_name = 'Person'
        verbose_name_plural = 'People'
        #ordering = ['-numero']

    grupofamiliar = models.ForeignKey('GrupoFamiliar', on_delete=models.CASCADE, verbose_name="Grupo Familiar", related_name="grupofamiliarpessoa_familia")
    pessoa = models.ForeignKey('Pessoa', on_delete=models.CASCADE, verbose_name="Pessoa", related_name="grupofamiliarpessoa_pessoa")
    observacao = models.TextField(verbose_name="Observação", null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "{} {}".format(self.grupofamiliar.nome, self.pessoa.nome)


class Ata(models.Model):
    """
    Classe com informacoes de ATA
    """
    class Meta:
        verbose_name = 'Council Minute'
        verbose_name_plural = 'Council Minutes'
        ordering = ['-numero']

    numero = models.IntegerField(verbose_name="Número")
    data = models.DateField()
    tags = models.CharField(max_length=256, null=True, blank=True)
    conteudo = models.TextField(null=True, blank=True, verbose_name="Conteúdo")
    arquivo = models.FileField(null=True, blank=True, upload_to="atas", verbose_name="arquivo da ata")

    history = HistoricalRecords()

    def __str__(self):
        return "{} - {}".format( self.numero, self.data.strftime("%d/%m/%y") )

class AtaAssembleia(models.Model):
    """
    Classe com informacoes de ATA da Assembleia
    """
    class Meta:
        verbose_name = 'Assembly Minute'
        verbose_name_plural = 'Assembly Minutes'
        ordering = ['-numero']

    numero = models.IntegerField(verbose_name="Número")
    data = models.DateField()
    tags = models.CharField(max_length=256, null=True, blank=True)
    conteudo = models.TextField(null=True, blank=True, verbose_name="Conteúdo")
    arquivo = models.FileField(null=True, blank=True, upload_to="atas_assembleias", verbose_name="arquivo da ata")

    history = HistoricalRecords()

    def __str__(self):
        return "{} - {}".format( self.numero, self.data.strftime("%d/%m/%y") )


class Batismo(models.Model):
    """
    Classe com informacoes de profissao de fe
    """
    class Meta:
        verbose_name = 'Baptism'
        verbose_name_plural = 'Baptisms'

    membro = models.OneToOneField(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    data_ato_publico = models.DateField(null=True, blank=True, verbose_name="Data Ato Público")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_b", null=True, blank=True)
    pastor = models.CharField(max_length=150, null=True, blank=True)
    igreja = models.CharField(max_length=150, null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class ProfissaoFe(models.Model):
    """
    Classe com informacoes de profissao de fe
    """
    class Meta:
        verbose_name = 'Profession of Faith'
        verbose_name_plural = 'Professions of Faith'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_exame = models.ForeignKey(Ata, on_delete=models.CASCADE, related_name="ata_exame", null=True, blank=True)
    data_ato_publico = models.DateField(null=True, blank=True, verbose_name="Data Ato Público")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao", null=True, blank=True)
    pastor = models.CharField(max_length=150, null=True, blank=True)
    igreja = models.CharField(max_length=150, null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class EntradaPorTransferencia(models.Model):
    """
    Classe com informacoes de Entradas por Transferência
    """
    class Meta:
        verbose_name = 'Entry by Transfer'
        verbose_name_plural = 'Entries by Transfer'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_et")
    igreja = models.CharField(max_length=150, verbose_name="Oriundo da Igreja")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class EntradaPorJurisdicao(models.Model):
    """
    Classe com informacoes de Entradas por Jurisdição
    """
    class Meta:
        verbose_name = 'Entry by Jurisdiction'
        verbose_name_plural = 'Entries by Jurisdiction'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_ej")
    igreja = models.CharField(max_length=150, null=True, blank=True, verbose_name="Oriundo da Igreja")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class TempoAfastamento(models.TextChoices):
    DETERMINADO = "D", "Tempo Determinado"
    INDETERMINADO = "I", "Tempo Indeterminado"


TEMPO_AFASTAMENTO = TempoAfastamento.choices  # legacy alias


class TipoDisciplina(models.IntegerChoices):
    ADMOESTACAO = 1, "Admoestação"
    AFASTAMENTO = 2, "Afastamento"
    DEPOSICAO = 3, "Deposição"
    EXCLUSAO = 4, "Exclusão"


class Disciplina(models.Model):
    # Aliases legados pra compatibilidade
    DISCIPLINA_ADMOESTACAO = TipoDisciplina.ADMOESTACAO
    DISCIPLINA_AFASTAMENTO = TipoDisciplina.AFASTAMENTO
    DISCIPLINA_DEPOSICAO = TipoDisciplina.DEPOSICAO
    DISCIPLINA_EXCLUSAO = TipoDisciplina.EXCLUSAO
    DISCIPLINA = TipoDisciplina.choices
    """
    Classe com informacoes de Disciplina
    """
    class Meta:
        verbose_name = 'Discipline'
        verbose_name_plural = 'Disciplines'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    tipo_disciplina = models.IntegerField(verbose_name="Tipo Disciplina", choices=TipoDisciplina.choices)
    tempo_afastamento = models.CharField(max_length=1, choices=TempoAfastamento.choices, null=True, blank=True)
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_d")

    history = HistoricalRecords()

    def __str__(self):
        return "{} - Ata: {} - Data: {}".format(self.membro.nome, self.ata_formalizacao.numero, self.ata_formalizacao.data.strftime("%d/%m/%y"))


class InclusaoRolSeparado(models.Model):
    """
    Classe com informacoes de Inclusão em Rol Separado
    """
    class Meta:
        verbose_name = 'Separate Roll Inclusion'
        verbose_name_plural = 'Separate Roll Inclusions'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_i")

    history = HistoricalRecords()

    def __str__(self):
        return "{} - Ata: {} - Data: {}".format(self.membro.nome, self.ata_formalizacao.numero, self.ata_formalizacao.data.strftime("%d/%m/%y"))


class BaixaPorTransferencia(models.Model):
    """
    Classe com informacoes de Baixas por Transferência
    """
    class Meta:
        verbose_name = 'Removal by Transfer'
        verbose_name_plural = 'Removals by Transfer'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_bt")
    igreja = models.CharField(max_length=150, verbose_name="Igreja de Destino")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class BaixaPorJurisdicao(models.Model):
    """
    Classe com informacoes de Baixas por Jurisdição
    """
    class Meta:
        verbose_name = 'Removal by Jurisdiction'
        verbose_name_plural = 'Removals by Jurisdiction'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_bj")
    igreja = models.CharField(max_length=150, verbose_name="Igreja de Destino", null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class BaixaPorPedido(models.Model):
    """
    Classe com informacoes de Baixas por Pedidos
    """
    class Meta:
        verbose_name = 'Removal by Request'
        verbose_name_plural = 'Removals by Request'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_bp")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class BaixaPorMaioridadeSemPrefessarFe(models.Model):
    """
    Classe com informacoes de Baixas por Completar Maioridade sem Professar Fé
    """
    class Meta:
        verbose_name = 'Removal by Age of Majority'
        verbose_name_plural = 'Removals by Age of Majority'

    membro = models.OneToOneField(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_mspf")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class BaixaPorFalecimento(models.Model):
    """
    Classe com informacoes de Baixas por Falecimentos
    """
    class Meta:
        verbose_name = 'Removal by Death'
        verbose_name_plural = 'Removals by Death'

    membro = models.OneToOneField(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_fal")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome

class BaixaPorAusencia(models.Model):
    """
    Classe com informacoes de Baixas por Ausencia
    """
    class Meta:
        verbose_name = 'Removal by Absence'
        verbose_name_plural = 'Removals by Absence'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_baus")
    referencia_inclusao_rol_separado = models.ForeignKey(InclusaoRolSeparado, on_delete=models.CASCADE, verbose_name="Referência Inclusão em Rol Separado")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome


class BaixaPorDisciplina(models.Model):
    """
    Classe com informacoes de Baixas por Disciplina
    """
    class Meta:
        verbose_name = 'Removal by Disciplinary Exclusion'
        verbose_name_plural = 'Removals by Disciplinary Exclusion'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_disc")
    referencia_disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, verbose_name="Referência da Disciplina")

    history = HistoricalRecords()

    def __str__(self):
        return "{} - Ata: {} - Data: {}".format(self.membro.nome, self.ata_formalizacao.numero, self.ata_formalizacao.data.strftime("%d/%m/%y"))


class Restauracao(models.Model):
    """
    Classe com informacoes sobre Restauracao
    """
    class Meta:
        verbose_name = 'Restoration'
        verbose_name_plural = 'Restorations'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_restau")
    referencia_disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, verbose_name="Referência da Disciplina")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome


class Oficio(models.TextChoices):
    DIACONO = "D", "Diácono"
    PRESBITERO = "P", "Presbítero"
    PASTOR = "R", "Pastor"
    DIACONO_EMERITO = "DE", "Diácono Emérito"
    PRESBITERO_EMERITO = "PE", "Presbítero Emérito"
    PASTOR_EMERITO = "RE", "Pastor Emérito"


ORDENACAO = Oficio.choices  # legacy alias


class Ordenacao(models.Model):
    """
    Classe com informacoes de Ordenação
    """
    class Meta:
        verbose_name = 'Ordination'
        verbose_name_plural = 'Ordinations'

    membro = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Membro")
    oficio = models.CharField(verbose_name="Ofício", max_length=2, choices=Oficio.choices)
    ata_formalizacao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Conselho", related_name="ata_formalizacao_ord")
    ata_assembleia = models.ForeignKey(AtaAssembleia, on_delete=models.CASCADE, verbose_name="Ata Assembleia", related_name="ata_assembleia")
    data_ordenacao = models.DateField(verbose_name="Data Ordenação/Instalação")
    ata_exoneracao = models.ForeignKey(Ata, on_delete=models.CASCADE, verbose_name="Ata Exoneração/Despojamento", related_name="ata_exoneracao_ord", null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.membro.nome


class TipoGrupo(models.TextChoices):
    CLASSE = "CLASSE", "Classe"
    PEQUENO_GRUPO = "PG", "Pequeno Grupo"
    SOCIEDADE = "GPO", "Sociedade"


TIPO_GRUPO = TipoGrupo.choices  # legacy alias

class Grupo(models.Model):
    """
    Classe com informacoes de um grupo
    """
    class Meta:
        verbose_name = 'Group'
        verbose_name_plural = 'Groups'
        ordering = ["nome"]

    tipo_grupo = models.CharField(verbose_name="Tipo Grupo", max_length=6, choices=TipoGrupo.choices, default=TipoGrupo.CLASSE)
    nome = models.CharField(max_length=100)

    professor = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Professor", related_name="professor_id")

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.nome

class ParticipanteGrupo(models.Model):
    """
    Classe com informacoes dos participantes de um grupo
    """
    class Meta:
        verbose_name = 'Group Participant'
        verbose_name_plural = 'Group Participants'
        #ordering = ["nome"]

    pessoa = models.ForeignKey(Pessoa, on_delete=models.CASCADE, verbose_name="Participante")
    grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE, verbose_name="Grupo")
    data_entrada = models.DateField(verbose_name="Data Entrada")
    data_saida = models.DateField(verbose_name="Data Saída", null=True, blank=True)

    history = HistoricalRecords()

    def __str__(self):
        return "%s" % self.pessoa.nome


class Diario(models.Model):
    """
    Classe com informacoes o diario de uma aula
    """
    class Meta:
        verbose_name = 'Class Diary'
        verbose_name_plural = 'Class Diaries'
        #ordering = ["nome"]

    data = models.DateField(verbose_name="Data", default=timezone.localdate)
    pauta = models.TextField(verbose_name="Pauta")
    grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE)

    history = HistoricalRecords()

    def __str__(self):
        return "{} - {}".format(self.grupo.nome, self.data)

class Presente(models.Model):
    """
    Classe com informacoes dos presentes de um diario
    """
    class Meta:
        verbose_name = 'Attendance'
        verbose_name_plural = 'Attendances'
        #ordering = ["nome"]

    diario = models.ForeignKey(Diario, on_delete=models.CASCADE)
    participante_grupo = models.ForeignKey(ParticipanteGrupo, on_delete=models.CASCADE)

    history = HistoricalRecords()

    def __str__(self):
        return "{} -> {}".format(str(self.diario), self.participante_grupo.pessoa.nome)

class PresenteVisitante(models.Model):
    """
    Classe com informacoes dos presentes visitantes (nao matriculados) de um diario
    """
    class Meta:
        verbose_name = 'Visitor Attendance'
        verbose_name_plural = 'Visitor Attendances'
        #ordering = ["nome"]

    diario = models.ForeignKey(Diario, on_delete=models.CASCADE)
    visitante = models.ForeignKey(Pessoa, on_delete=models.CASCADE)

    history = HistoricalRecords()

    def __str__(self):
        return "{} -> {}".format(str(self.diario), self.visitante.nome)

