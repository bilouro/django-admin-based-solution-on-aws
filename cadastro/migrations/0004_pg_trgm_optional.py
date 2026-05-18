"""Indexes pg_trgm GIN para search substring (ILIKE %query%).

Aplicado em v2.0 deploy. ILIKE substring no admin search vira de seq scan
(~30-150ms hoje, ~500ms-2s se base crescer 10x) para lookup GIN (~5-15ms).

Custo: indexes GIN sao ~30% maiores em disco e ~20% mais lentos em
INSERT/UPDATE. Aceitavel para uma base read-heavy de igreja com poucas
escritas/dia.

Pra reverter: python manage.py migrate cadastro 0003
"""
from django.db import migrations


SQL = [
    (
        "CREATE EXTENSION IF NOT EXISTS pg_trgm;",
        # Nao DROP a extension no rollback (outras tabelas podem usar)
        "SELECT 1;",
    ),
    (
        "CREATE INDEX IF NOT EXISTS idx_pessoa_nome_trgm "
        "ON cadastro_pessoa USING GIN (nome gin_trgm_ops);",
        "DROP INDEX IF EXISTS idx_pessoa_nome_trgm;",
    ),
    (
        "CREATE INDEX IF NOT EXISTS idx_pessoa_observacao_trgm "
        "ON cadastro_pessoa USING GIN (observacao gin_trgm_ops);",
        "DROP INDEX IF EXISTS idx_pessoa_observacao_trgm;",
    ),
    (
        "CREATE INDEX IF NOT EXISTS idx_diario_pauta_trgm "
        "ON cadastro_diario USING GIN (pauta gin_trgm_ops);",
        "DROP INDEX IF EXISTS idx_diario_pauta_trgm;",
    ),
    (
        "CREATE INDEX IF NOT EXISTS idx_ata_tags_trgm "
        "ON cadastro_ata USING GIN (tags gin_trgm_ops);",
        "DROP INDEX IF EXISTS idx_ata_tags_trgm;",
    ),
    (
        "CREATE INDEX IF NOT EXISTS idx_ataassembleia_tags_trgm "
        "ON cadastro_ataassembleia USING GIN (tags gin_trgm_ops);",
        "DROP INDEX IF EXISTS idx_ataassembleia_tags_trgm;",
    ),
]


class Migration(migrations.Migration):
    dependencies = [
        ("cadastro", "0003_v2_indexes"),
    ]

    operations = [migrations.RunSQL(sql, reverse_sql) for sql, reverse_sql in SQL]
