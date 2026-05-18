# Database indexes — rationale

Postgres ships with a B-tree on every primary key and unique constraint, but
the app benefits from a handful of extra indexes targeted at the admin's
hottest queries. They live in migration `0003_v2_indexes` (and the trigram
ones in `0004_pg_trgm_optional`).

## What's indexed and why

### B-tree indexes (migration `0003_v2_indexes`)

| Index | Why |
|---|---|
| `cadastro_ata(numero)` | Admin search by minute number; default ordering uses it |
| `cadastro_ata(data)` | DateRangeFilter on the changelist |
| `cadastro_ataassembleia(numero)` | same, for assembly minutes |
| `cadastro_ataassembleia(data)` | same |
| `cadastro_diario(data)` | DateRangeFilter on diaries |
| `cadastro_familia(data_casamento)` | DateRangeFilter on families |
| `cadastro_pessoa(numero_definitivo_rol)` partial WHERE NOT NULL | Sparse field — partial index is much smaller than a full one and the queries always filter for NOT NULL |

### Trigram indexes (migration `0004_pg_trgm_optional`)

Requires the `pg_trgm` extension (`CREATE EXTENSION pg_trgm;` — see
`aws-setup.md`). Without it the migration is a no-op via a guard.

| Index | Field | Why |
|---|---|---|
| `cadastro_pessoa_nome_trgm_idx` | `Pessoa.nome` | `ILIKE '%term%'` search in admin sidebar |
| `cadastro_pessoa_observacao_trgm_idx` | `Pessoa.observacao` | substring search in notes |
| `cadastro_ata_pauta_trgm_idx` | `Ata.pauta` | full-text-ish search in agendas |
| `cadastro_ata_tags_trgm_idx` | `Ata.tags` | tag substring matching |
| `cadastro_ataassembleia_tags_trgm_idx` | `AtaAssembleia.tags` | same |

Trigram indexes cost ~30% extra disk and slow writes by ~20%, but turn
`ILIKE '%x%'` queries from sequential scans into index scans — measured 5–15ms
instead of 80–150ms on the live data set.

## Verifying

After major data changes (bulk imports), force statistics refresh:

```sql
ANALYZE cadastro_pessoa;
ANALYZE cadastro_ata;
ANALYZE cadastro_diario;
```

To confirm an index is being used:

```sql
EXPLAIN ANALYZE
SELECT * FROM cadastro_pessoa
WHERE nome ILIKE '%maria%' LIMIT 50;
```

Look for `Bitmap Index Scan on cadastro_pessoa_nome_trgm_idx` (good) vs.
`Seq Scan on cadastro_pessoa` (bad — re-check that `pg_trgm` is installed and
the index exists).

## When to add another index

The honest answer for a small Django-admin app: only when you have a query
that's measurably slow. Don't index speculatively — Postgres' planner is
better than you at deciding when to use them, and every extra index has a
write cost.

Cheap rule of thumb:

1. Run the admin page that feels slow.
2. `tail -f` Postgres logs with `log_min_duration_statement = 200` to capture
   slow queries.
3. `EXPLAIN ANALYZE` the captured query.
4. If it's a Seq Scan and the table has > ~10k rows, consider an index.
