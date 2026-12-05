# autorIA

Plataforma de auxílio à escrita e catalogação de obras literárias com inteligência artificial, construída com **Clean Architecture**, **DDD (Domain-Driven Design)** e **TDD estrito**. O projeto é dividido em 5 bounded contexts (specs SDD) implementados sequencialmente por subagentes especializados.

> 🏗️ Projeto desenvolvido sob o modelo **Tech Lead Orquestrador Puro**: o lead gerencia o plano, dispara 1 subagente por etapa, audita a entrega e faz o commit — não escreve código de aplicação.

---

## Visão Geral

O **autorIA** apoia todo o ciclo de vida de uma obra literária:

| Contexto | Spec | Responsabilidade |
|----------|------|------------------|
| **Infra & Arquitetura Base** | `specs/00_arquitetura_e_ddd.md` | Docker Compose, Clean Architecture, validação de `.env`, `/healthz` |
| **BibliotecarIA** | `specs/01_spec_bibliotecaria.md` | Ingestão de PDF em 2 etapas, cascata ISBN/ISNI, Qdrant RAG |
| **Roteirização** | `specs/02_spec_roteirizacao.md` | CRUD de roteiros, parser YAML/Markdown, retomada incremental |
| **Estúdio de Escrita** | `specs/03_spec_estudio_escrita.md` | Motor de prompts, Quality Gate determinístico, SSE, revisão cirúrgica |
| **Frontend** | `specs/04_spec_frontend_react.md` | SPA React + TypeScript + Tailwind + Zustand com 3 telas |

---

## Estrutura de Diretórios

```
autoria/
├── specs/                              # 5 especificações SDD (fonte de verdade)
│   ├── 00_arquitetura_e_ddd.md
│   ├── 01_spec_bibliotecaria.md
│   ├── 02_spec_roteirizacao.md
│   ├── 03_spec_estudio_escrita.md
│   └── 04_spec_frontend_react.md
├── docker-compose.yml                  # qdrant, backend, frontend (portas 127.0.0.1)
├── .env.example                        # Contrato de variáveis de ambiente (sem segredos)
├── .gitignore                          # Ignora .env, dados/, node_modules, dist, caches
├── dados/                              # Dados persistentes (qdrant_storage, fontes, roteiros)
│   ├── fontes/
│   ├── qdrant_storage/
│   └── roteiros/
├── backend/                            # FastAPI + Python (Clean Architecture)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env
│   ├── conftest.py
│   ├── src/
│   │   ├── main.py                     # Bootstrap: valida .env, wiring de infra, routers
│   │   ├── domain/                     # Entidades e ports (zero dependência externa)
│   │   │   ├── bibliotecaria/          # Obra, Chunk, MetadadosCatalogo, FonteExterna
│   │   │   ├── roteirizacao/           # LivroRoteiro, Capitulo, Unidade, TextoGerado
│   │   │   ├── estudio_escrita/        # SessaoEscrita, BlocoGerado, RevisaoCirurgica
│   │   │   └── shared/                 # Ports de configuração, clock, logger
│   │   ├── application/                # Casos de uso por contexto
│   │   ├── infrastructure/             # Adaptadores: Qdrant, FS, NIM, HTTP, PDF, config
│   │   └── entrypoints/                # FastAPI routers: /healthz, /api/bibliotecaria, /api/roteiros, /api/estudio
│   │   └── tests/                      # pytest (unit, integration, acceptance)
│   └── ...
└── frontend/                           # React + TypeScript + Vite + Tailwind + Zustand
    ├── Dockerfile
    ├── package.json
    ├── tsconfig.json (strict: true)
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── vitest.config.ts
    ├── .env.example
    └── src/
        ├── domain/                     # Modelos de domínio frontend
        ├── application/                # Serviços HTTP + SSE tipados
        ├── infrastructure/             # http.client, sse.client, dto adapters
        ├── store/                      # Zustand stores (3 lojas por domínio)
        ├── shared/                     # Constantes, validadores, utilitários
        ├── entrypoints/                # App.tsx, router, páginas, componentes
        └── tests/                      # Vitest + React Testing Library (VIT-01 a VIT-16)
```

---

## Stack Tecnológica

### Backend
- **FastAPI** + **Uvicorn** (Python 3.12-slim)
- **Qdrant** (banco vetorial, coleção `bibliotecaria_obras`, 1024 dims, índices MatchText)
- **NVIDIA NIM** (embeddings `baai/bge-m3`, catálogo `meta/llama-3.1-8b-instruct`)
- **BrasilAPI → GoogleBooks → OpenLibrary** (cascata de metadados por ISBN)
- **ISNI SRU** (datas de autor)
- **pytest** (8 + 22 + 16 + 26 = 72 testes backend, 100% verde)

### Frontend
- **React 18** + **TypeScript** (`strict: true`)
- **Vite 6** + **TailwindCSS 3**
- **React Router DOM 6** (3 telas: BibliotecarIA, Gestor de Roteiros, Estúdio de Escrita)
- **Zustand** (3 stores por domínio)
- **fetch** (wrapper tipado) + **EventSource** (SSE com reconexão controlada)
- **Vitest** + **React Testing Library** (23 testes, 100% verde)

---

## Como Rodar

### Pré-requisitos
- Docker e Docker Compose
- Variáveis de ambiente: copie `.env.example` para `.env` e preencha os valores reais (NVIDIA_API_KEY, etc.)

### Subir todos os containers (produção/local)
```bash
docker compose up -d --build
```

Os 3 serviços ficam expostos apenas em `127.0.0.1`:

| Serviço | Porta | Healthcheck |
|---------|-------|-------------|
| Qdrant | `127.0.0.1:6333` | TCP /dev/tcp |
| Backend (FastAPI) | `127.0.0.1:8000` | `GET /healthz` |
| Frontend (Vite) | `127.0.0.1:5173` | HTTP 200 |

### Verificar health
```bash
curl http://127.0.0.1:8000/healthz
# → {"status":"ok"}
```

### Testes Backend (pytest)
```bash
cd backend
python -m pytest src/tests/ -v
# Resultado esperado: XX passed, 0 failed
```

### Testes Frontend (Vitest)
```bash
cd frontend
npm install
npx vitest run      # 23/23 verde
npx tsc --noEmit    # exit 0 (strict: true)
npm run build       # exit 0, gera dist/
```

---

## Endpoints da API

### Sistemas
| Método | Caminho | Descrição |
|--------|---------|-----------|
| GET | `/healthz` | Health check |

### BibliotecarIA (`/api/bibliotecaria/*`)
| Método | Caminho | Descrição |
|--------|---------|-----------|
| POST | `/analisar-pdf` | Análise prévia de PDF (detecta ISBN, cascata metadados, ISNI) |
| POST | `/catalogar` | Catálogo da obra no RAG (chunking 1000/150, Qdrant) |
| GET | `/obras` | Lista obras indexadas |
| POST | `/reindexar` | Reindexação idempotente do acervo |

### Roteirização (`/api/roteiros/*`)
| Método | Caminho | Descrição |
|--------|---------|-----------|
| POST | `/` | Criar roteiro |
| GET | `/` | Listar roteiros |
| GET | `/{id}` | Ler roteiro |
| POST | `/{id}/capitulos` | Criar capítulo |
| GET | `/{id}/capitulos/{capitulo_id}` | Ler capítulo |
| POST | `/{id}/capitulos/{capitulo_id}/unidades` | Criar unidade |
| GET | `/{id}/capitulos/{capitulo_id}/unidades/{unidade_id}` | Ler unidade |
| PATCH | `/{id}/capitulos/{capitulo_id}/unidades/{unidade_id}` | Atualizar unidade (parcial) |
| DELETE | `/{id}/capitulos/{capitulo_id}/unidades/{unidade_id}` | Excluir unidade |
| GET | `/{id}/proxima-unidade-pendente` | Retomada incremental |

### Estúdio de Escrita (`/api/estudio/*`)
| Método | Caminho | Descrição |
|--------|---------|-----------|
| POST | `/gerar-unidade` | Geração streaming SSE (iniciado → fragmento → qualitygate → concluido) |
| POST | `/revisar-cirurgico` | Revisão cirúrgica SSE (sugestão → concluido com texto_antes/texto_depois) |
| GET | `/modelos` | Lista modelos disponíveis (`NVIDIA_WRITER_OPTIONS`) |
| GET | `/sessoes/{roteiro_id}` | Sessões de escrita |

---

## Critérios de Aceitação Cumpridos

| ID | Critério | Status |
|----|----------|--------|
| AC-01 | 3 containers healthy via docker compose | ✅ |
| AC-02 | Portas vinculadas apenas a 127.0.0.1 | ✅ |
| AC-03 | GET /healthz retorna 200 {"status":"ok"} | ✅ |
| AC-04 | Qdrant, backend, frontend healthy | ✅ |
| AC-05 | Qdrant coleção 1024 dims + índices MatchText | ✅ |
| AC-06 | Isolamento de camadas (domain sem deps externas) | ✅ |
| AC-07 | Resiliência a docker compose down/up | ✅ |
| AC-08 | Validação estrita de .env | ✅ |
| AC-09 | Catálogo indexa e busca | ✅ |
| AC-10 | Reindexação idempotente | ✅ |
| AC-11 | Geração streaming SSE | ✅ |
| AC-12 | Revisão cirúrgica com Diff Antes/Depois | ✅ |
| AC-FE-01 a AC-FE-07 | Frontend: build, TS, testes, sem chaves NVIDIA, responsividade, isolamento de modelos | ✅ |

---

## Regras do Projeto

1. **Tech Lead Orquestrador Puro**: o lead não escreve código de aplicação; dispara 1 subagente por etapa, audita e commita.
2. **TDD estrito**: testes escritos primeiro (red), depois implementação até 100% verde.
3. **Clean Architecture**: `domain/` sem dependências de frameworks/infra; wiring apenas em `main.py`.
4. **Separação Backend vs Frontend**: etapas executadas e commitadas sequencialmente.
5. **Git**: nenhum `git push` (feito exclusivamente pelo humano); nenhum `git reset --hard` / `git clean -fd` / `git checkout .` sem OK explícito.
6. **Variáveis sensíveis**: `.env` e `dados/qdrant_storage/` são ignorados pelo git.

---

## Histórico de Commits (pipeline)

```
6813295 feat(frontend):  implementa SPA React/TS com BibliotecarIA, Roteiros e Estudio SSE (Spec 04)
bde5433 feat(estudio):   implementa motor de prompts, quality gate deterministico, SSE e revisao cirurgica (Spec 03)
32c9271 feat(roteirizacao): implementa CRUD de roteiros, parser YAML/MD e retomada incremental (Spec 02)
893efdb feat(bibliotecaria): implementa ingestao 2 etapas, cascata ISBN/ISNI e Qdrant RAG (Spec 01)
df388b9 feat(infra):      setup docker compose, clean architecture e validacao de ambiente (Spec 00)
c76effd feat(specs):      adiciona 5 especificacoes da Fase SDD do autorIA
```

---

## Licença

Projeto interno autorIA — Fase SDD.