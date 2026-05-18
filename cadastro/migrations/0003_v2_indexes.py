"""Indexes adicionais p/ filtros e search introduzidos em v2.0.

Complementa os indexes do db_indexes_analysis.md (criados em v1.x sob Dj 1.8).
Cobre Ata/AtaAssembleia (eram sem nenhum index nao-PK), Diario.data standalone,
Familia.data_casamento (DateRangeFilter novo), e Pessoa.numero_definitivo_rol
parcial (ComRolListFilter).
"""
from django.db import migrations


SQL = [
    (
        # Ata - search por numero + ordering -numero
        "CREATE INDEX IF NOT EXISTS idx_ata_numero ON cadastro_ata (numero);",
        "DROP INDEX IF EXISTS idx_ata_numero;",
    ),
    (
        # Ata - DateRangeFilter por data
        "CREATE INDEX IF NOT EXISTS idx_ata_data ON cadastro_ata (data);",
        "DROP INDEX IF EXISTS idx_ata_data;",
    ),
    (
        # AtaAssembleia - search por numero + ordering -numero
        "CREATE INDEX IF NOT EXISTS idx_ataassembleia_numero ON cadastro_ataassembleia (numero);",
        "DROP INDEX IF EXISTS idx_ataassembleia_numero;",
    ),
    (
        # AtaAssembleia - DateRangeFilter por data
        "CREATE INDEX IF NOT EXISTS idx_ataassembleia_data ON cadastro_ataassembleia (data);",
        "DROP INDEX IF EXISTS idx_ataassembleia_data;",
    ),
    (
        # Diario.data standalone (composite (grupo_id, data) so ajuda quando filtra por grupo)
        "CREATE INDEX IF NOT EXISTS idx_diario_data ON cadastro_diario (data);",
        "DROP INDEX IF EXISTS idx_diario_data;",
    ),
    (
        # Familia.data_casamento - DateRangeFilter (substitui date_hierarchy)
        "CREATE INDEX IF NOT EXISTS idx_familia_data_casamento ON cadastro_familia (data_casamento);",
        "DROP INDEX IF EXISTS idx_familia_data_casamento;",
    ),
    (
        # Pessoa.numero_definitivo_rol parcial - ComRolListFilter
        # Index parcial economiza ~70% de espaco vs full B-tree
        "CREATE INDEX IF NOT EXISTS idx_pessoa_rol_partial "
        "ON cadastro_pessoa (numero_definitivo_rol) "
        "WHERE numero_definitivo_rol IS NOT NULL;",
        "DROP INDEX IF EXISTS idx_pessoa_rol_partial;",
    ),
]


class Migration(migrations.Migration):
    dependencies = [
        ("cadastro", "0002_alter_diario_data_historicalata_and_more"),
    ]

    operations = [migrations.RunSQL(sql, reverse_sql) for sql, reverse_sql in SQL]
