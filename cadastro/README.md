# `cadastro/` — Django app

The whole domain lives here. 27 models, ~25 ModelAdmins, custom filters,
inlines, audit mixin, and the reports/diary/visitor sub-apps.

> Class and field names are in **Portuguese** (the project was originally
> built in Portuguese and changing them would invalidate the historical
> migrations and the in-place data). Meta `verbose_name` and `verbose_name_plural`
> are in **English** so the admin UI is fully readable.

## Files

| File | Purpose |
|---|---|
| `models.py` | 27 `Model` classes + business rules (`save`, properties, validators) |
| `admin.py` | All `ModelAdmin` declarations, custom `SimpleListFilter`s, mixins (`AuditoriaMixin`, `EscondeGenericoAdmin`) |
| `views.py` / `urls.py` | Public-facing endpoints (visitor registration, frequency report) |
| `migrations/` | 0001–0007. Initial = Django 1.8 era schema (faked on legacy DBs), 0002+ are the Dj5.2 era including the 27 `Historical*` tables |
| `celular/` | Self-service visitor sign-up via mobile |
| `diario/` | Batch creation of monthly attendance diaries |
| `relatorios/` | Frequency / attendance reports |

## Data model — high level

```
                                          ┌─────────────────┐
                                          │ Council Minute  │  PDF on S3
                                          └─────────────────┘
                                                  ▲ many
                       ┌──────────────────────────┼──────────────────┐
                       │                          │                  │
              ┌────────┴─────────┐      ┌─────────┴────────┐  ┌──────┴───────┐
              │     Person       │◄────►│   Family group   │  │  Assembly    │
              │ (central entity) │      │   (EBD class,    │  │   Minute     │
              └────────┬─────────┘      │   small group)   │  └──────────────┘
                       │                └──────────────────┘
        ┌──────────────┼──────────────┬───────────────────┐
        ▼              ▼              ▼                   ▼
  Baptism      Profession        Entry/Removal      Ordination
                 of Faith        (8 subtypes)
```

Every business model has `HistoricalRecords()` from
[`django-simple-history`](https://django-simple-history.readthedocs.io/) — so
every save creates a full snapshot row with timestamp + user.

## Admin plugin matrix

| Admin | Export | Import | History | DateRange | Dropdown filter | Facets |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `PessoaAdmin` | ✅ | — | ✅ | `data_nascimento` | ✅ | ✅ |
| `AtaAdmin` | ✅ | — | ✅ | `data` | — | ✅ |
| `AtaAssembleiaAdmin` | ✅ | — | ✅ | `data` | — | ✅ |
| `GrupoFamiliarAdmin` | ✅ | — | ✅ | — | ✅ | ✅ |
| `FamiliaAdmin` | — | — | — | `data_casamento` | ✅ | ✅ |
| `GrupoAdmin` | ✅ | — | ✅ | — | — | ✅ |
| `DiarioAdmin` | ✅ | — | ✅ | `data` | ✅ | ✅ |
| `OrdenacaoAdmin` | ✅ | — | ✅ | `data_ordenacao` | — | ✅ |

The other ~20 admins (`Batismo`, `BaixaPor*`, `EntradaPor*`, `Disciplina`, etc.)
are hidden from the index via `EscondeGenericoAdmin` and only appear as
inlines under `Pessoa`. They still have audit history.

## Audit panel

`templates/admin/_auditoria.html` renders a unified timeline at the bottom of
a `Pessoa` change form, aggregating changes from the parent record AND all
inline children (baptisms, ordinations, families, etc.) into a single sorted
list. Implemented by `AuditoriaMixin` in `admin.py`.

## Running tests against this app

```bash
pytest tests/test_admin_smoke.py -v
```

The suite auto-discovers every registered `ModelAdmin` and parametrizes 5
checks per admin (changelist, add form, search, list filters, sorting). With
the bundled admins it produces ~100 tests.
