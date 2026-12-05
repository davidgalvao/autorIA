# Spec 00 — Arquitetura e DDD — autorIA

**Projeto:** autorIA
**Contexto:** Arquitetura geral, bounded contexts, Clean Architecture, infraestrutura e contratos de ambiente
**Versão:** 1.0
**Status:** Especificação de arquitetura (sem implementação)
**Idioma:** Português do Brasil
**Arquivo:** `specs/00_arquitetura_e_ddd.md`

---

## 0. Resumo executivo

autorIA é um aplicativo web 100% local, acessível exclusivamente por `127.0.0.1`, orquestrado com Docker Compose. Não utiliza banco de dados relacional. A persistência é dividida entre:

- **Qdrant** (coleção `bibliotecaria_obras`): vetores de 1024 dimensões (modelo `baai/bge-m3` via NVIDIA NIM) + payload completo de cada chunk.
- **Filesystem local** (`./dados`, montado como volume): PDFs originais, `metadados.json`, roteiros, capítulos, unidades e textos gerados/revisados.

Todos os provedores de IA são 100% NVIDIA NIM consumidos via OpenAI SDK. O backend é Python 3.12 + FastAPI; o frontend é React + TypeScript + Vite + TailwindCSS.

As regras de domínio (invariantes) da Seção 7 regem todos os contextos e são respeitadas por esta especificação.

---

## 1. Pressupostos e restrições do ambiente

- Acesso apenas via `127.0.0.1` (localhost). Nenhuma porta publicada em `0.0.0.0`.
- 3 serviços Docker: `qdrant`, `backend`, `frontend`.
- Rede Docker interna entre serviços (`qdrant` alcançável pelo backend pelo nome do serviço dentro da rede; exposto ao host somente em `127.0.0.1`).
- Resiliência a `docker compose down`: volumes persistem (`qdrant_storage` nomeado, `./dados` bind mount).
- `.env` existente já define as variáveis de NVIDIA NIM e Qdrant (Seção 6).
- Sem banco relacional; sem ORM; sem migrations.

---

## 2. Mapa de Bounded Contexts

Os quatro bounded contexts definidos são: `Bibliotecaria`, `Roteirizacao`, `EstudioEscrita` e `Infra/Shared`. Nenhum contexto depende de outro de forma cíclica.

### 2.1 Bibliotecaria

**Responsabilidade.** Ingestão, catálogo e indexação semântica de obras.

- Etapa 1 `POST /api/bibliotecaria/analisar-pdf`: recebe PDF (e ISBN/ISNI opcional), extrai texto das primeiras páginas, detecta ISBN por regex, consulta APIs externas em cascata (BrasilAPI ISBN → Google Books → Open Library) e ISNI SRU para datas de nascimento/morte do autor, usa `NVIDIA_CATALOG_MODEL` **apenas** para sugerir campos faltantes (`area_conhecimento`, `tema`, `posicao` [`a_favor`|`contra`|`neutro`], `resumo`) e devolve um rascunho destacando campos vazios/incertos.
- Etapa 2 `POST /api/bibliotecaria/catalogar`: recebe arquivo temporário + metadados revisados/completados pelo autor; salva PDF e `metadados.json` em `./dados/fontes/<slug-autor>/<slug-obra>/`; fatia o texto em chunks (`size=1000`, `overlap=150`); gera embeddings e indexa no Qdrant com índices `MatchText` em `autor`, `obra`, `area_conhecimento` e `tema`.
- Endpoint para reindexar o acervo inteiro a partir do disco (`./dados/fontes/**`).

**Agregados / entidades principais:**

| Entidade | Tipo | Descrição |
|---|---|---|
| `Obra` | Agregado raiz | `obra_id`, `autor`, `obra` (título), `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao`, `resumo`, metadados de arquivo. |
| `Chunk` | Entidade | Fatia de texto de uma obra com vetor (1024 dims) e payload completo (`obra_id`, `autor`, `obra`, `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao`, `regiao`, `resumo`, `texto`). |
| `AnalisePDF` | DTO transient | Rascunho da Etapa 1 (não é agregado persistido). |
| `SessaoIndexacao` | Entidade | Execução de indexação ou reindexação do acervo. |

**Portas (interfaces de domínio):**

- `IPortoExtraicaoPDF`: extrai texto das primeiras páginas de um PDF.
- `IPortoDetectaISBN`: detecta ISBN por regex no texto extraído.
- `IPortoConsultaCatalogoExterno`: consulta em cascata BrasilAPI ISBN → Google Books → Open Library.
- `IPortoConsultaISNI`: consulta ISNI SRU para datas de nascimento/morte do autor.
- `IPortoSugerirCamposFaltantes`: usa `NVIDIA_CATALOG_MODEL` para sugerir `area_conhecimento`, `tema`, `posicao`, `resumo`.
- `IPortoRepositorioObras`: persiste e lê `metadados.json` e PDF no disco (`./dados/fontes/...`).
- `IPortoVectorStore`: grava/consulta/exclui vetores + payload no Qdrant; cria coleção; garante índices `MatchText`; reindexa acervo.
- `IPortoGeradorEmbedding`: gera vetores de 1024 dims com `baai/bge-m3` via NVIDIA NIM.

**Adaptadores (candidatos):**

- Adaptador PDF (extração de texto) → `IPortoExtraicaoPDF`.
- Adaptador HTTP cliente para BrasilAPI/Google Books/Open Library → `IPortoConsultaCatalogoExterno`.
- Adaptador HTTP cliente ISNI SRU → `IPortoConsultaISNI`.
- Adaptador NVIDIA NIM (OpenAI SDK) para embeddings e chat de catálogo → `IPortoGeradorEmbedding` / `IPortoSugerirCamposFaltantes`.
- Adaptador Filesystem (`./dados/fontes/...`) → `IPortoRepositorioObras`.
- Adaptador Qdrant (coleção `bibliotecaria_obras`) → `IPortoVectorStore`.

### 2.2 Roteirizacao

**Responsabilidade.** Estruturação do roteiro de escrita: leitura e escrita de capítulos (`meta.yaml`) e unidades granulares (um arquivo `.md` por parágrafo). Não gera texto; somente organiza, serializa e valida a estrutura fonte consumida pelo Estúdio de Escrita.

**Agregados / entidades principais:**

| Entidade | Tipo | Descrição |
|---|---|---|
| `Roteiro` | Agregado raiz | Identificado por `roteiro_id` (slug do diretório em `./dados/roteiros/`); contém capítulos. |
| `Capitulo` | Entidade | Pasta dentro de um roteiro; possui `meta.yaml`. |
| `Unidade` | Entidade | Um parágrafo; arquivo `.md` com frontmatter YAML + corpo markdown. |

**Frontmatter YAML obrigatório da unidade:** `id`, `tese`, `rag_query`, `temas_busca`, `fontes_prioritarias` (lista de {`autor`, `obra_contem`}), `evidencias_obrigatorias`, `desenvolvimentos_obrigatorios`, `escopo_excluido`, `tamanho_esperado` e seção `# Instrução`.

**Portas:**

- `IPortoLeitorRoteiro`: lê capítulos e unidades do disco.
- `IPortoEscritorRoteiro`: grava/atualiza capítulos e unidades no disco.
- `IPortoSerializadorFrontmatter`: parse/serialização do YAML do frontmatter da unidade.
- `IPortoValidadorEstruturaUnidade`: valida presença e consistência dos campos obrigatórios do frontmatter.

**Adaptadores (candidatos):**

- Adaptador Filesystem YAML/Markdown (`./dados/roteiros/<roteiro>/<capitulo>/`) → `IPortoLeitorRoteiro` / `IPortoEscritorRoteiro`.
- Adaptador YAML nativo → `IPortoSerializadorFrontmatter`.

### 2.3 EstudioEscrita

**Responsabilidade.** Geração de texto de unidades em streaming (SSE), unidade por unidade, com modelo selecionado dinamicamente no Estúdio (`NVIDIA_WRITER_OPTIONS`, default `NVIDIA_WRITER_DEFAULT`); revisão cirúrgica pós-liberação com Diff Antes vs. Depois e aceite/descarte; persistência incremental de `.gerado.md` em disco. Não depende de banco relacional.

**Agregados / entidades principais:**

| Entidade | Tipo | Descrição |
|---|---|---|
| `SessaoEscrita` | Agregado raiz | `id`, `roteiro_id`, `unidade_id`, `modelo_selecionado`, `status` (`aguardando`\|`gerando`\|`revisando`\|`aprovado`\|`descartado`), `texto_antes`, `texto_depois`, `created_em`. |
| `BlocoGerado` | Entidade | `unidade_id`, `texto`, `aprovado_em`, `modelo_usado`, `qualitygate_resultado` (`status` APROVADO\|REPROVADO + `pendencias`). |
| `RevisaoCirurgica` | Entidade | Trecho selecionado, comando (`Aprofundar`\|`Reescrever`\|`Enxugar`\|`Checar Anacronismos`\|prompt livre), sugestão via SSE, Diff, aceite/descarte, estado atualizado em disco. |
| `QualityGateResultado` | Value object | Resultado da validação determinística de cobertura de evidências e desenvolvimentos obrigatórios. |

**Portas:**

- `IPortoGeradorTextoStreaming`: geração via SSE com modelo selecionado; injeta voz autoral (português do Brasil, tratamento "você"), regra dura anti-anacronismo, resumo de unidades anteriores, trechos recuperados da BibliotecarIA (RAG), evidências obrigatórias e escopo excluído.
- `IPortoQualityGate`: validação determinística (sem LLM) de cobertura de evidências/desenvolvimentos obrigatórios antes de aprovar o bloco.
- `IPortoBuscaSemantica`: recupera trechos da BibliotecarIA via Qdrant (consulta `rag_query` + `temas_busca`).
- `IPortoRepositorioUnidadesGeradas`: grava/ler `.gerado.md` em `./dados/roteiros/<roteiro>/<capitulo>/`.
- `IPortoRevisaoCirurgica`: recebe trecho + comando, produz sugestão via SSE com Diff Antes/Depois, registra aceite ou descarte.

**Adaptadores (candidatos):**

- Adaptador NVIDIA NIM (OpenAI SDK, modelo do seletor do Estúdio) → `IPortoGeradorTextoStreaming`.
- Adaptador Qdrant (busca semântica por `rag_query`) → `IPortoBuscaSemantica`.
- Adaptador Filesystem (`.gerado.md`) → `IPortoRepositorioUnidadesGeradas`.
- Adaptador SSE/FastAPI → transporte de streaming e Diff para o frontend.

### 2.4 Infra/Shared (possível)

**Responsabilidade.** Preocupações transversais compartilhadas: carregamento de `.env`, configurações/settings, logging, clock, exceções de infraestrutura, clientes HTTP genéricos, serialização JSON/YAML e o kernel de Clean Architecture (casos de uso como orquestradores, injeção de dependência). Não contém regras de negócio.

**Estruturas de suporte (não de domínio):** `Settings`, `AppConfig`, `Logger`, `HttpClient`, `UnitOfWork` abstrato (se adotado).

**Portas:**

- `IPortoConfiguracao`: leitura de variáveis de ambiente (obrigatórias vs opcionais, defaults).
- `IPortoLogger`: saída de log estruturado.
- `IPortoClock`: fonte de tempo (para testes determinísticos).

**Adaptadores (candidatos):**

- Adaptador `pydantic-settings` / `python-dotenv` → `IPortoConfiguracao`.
- Adaptador `logging` / `structlog` → `IPortoLogger`.
- Adaptador `datetime` (testável) → `IPortoClock`.

### 2.5 Relacionamento entre contextos (resumo)

| Contexto | Depende de | Fornece para |
|---|---|---|
| Bibliotecaria | Infra/Shared | EstudioEscrita (trechos via RAG/Qdrant), Roteirizacao (metadados de obra) |
| Roteirizacao | Infra/Shared | EstudioEscrita (estrutura de unidades, frontmatter) |
| EstudioEscrita | Bibliotecaria (leitura apenas), Roteirizacao (leitura apenas), Infra/Shared | Frontend (SSE, Diff) |
| Infra/Shared | — | Todos |

EstudioEscrita lê (nunca escreve) a coleção da BibliotecarIA. A BibliotecarIA nunca usa modelos da lista `NVIDIA_WRITER_OPTIONS` (modelos fixos próprios).

---

## 3. Árvore de diretórios — Clean Architecture (backend Python)

```
autoria/                         # raiz do repositório
├── .env                           # variáveis de ambiente (contrato na Seção 6)
├── .gitignore
├── docker-compose.yml             # contrato na Seção 5
├── specs/                         # especificações de domínio e contrato (Markdown, sem código)
│   ├── 00_arquitetura_e_ddd.md    # este documento
│   ├── 01_spec_bibliotecaria.md   # (planejado)
│   ├── 02_spec_roteirizacao.md    # (planejado)
│   └── 03_spec_estudio_escrita.md # já existente
├── backend/                       # Python 3.12 + FastAPI
│   ├── Dockerfile
│   ├── requirements.txt / pyproject.toml
│   ├── .env.example
│   ├── src/
│   │   ├── domain/                # CAMADA MAIS INTERNA — zero dependências de frameworks/infra
│   │   │   ├── bibliotecaria/     # agregados, entidades, value objects, exceções, portas (interfaces) de Bibliotecaria
│   │   │   ├── roteirizacao/      # agregados, entidades, value objects, exceções, portas de Roteirizacao
│   │   │   ├── estudio_escrita/   # agregados, entidades, value objects, exceções, portas de EstudioEscrita
│   │   │   └── shared/            # kernel, portas de infra, eventos de domínio, exceções base
│   │   │       ├── ports/
│   │   │       └── kernel/
│   │   ├── application/           # CASOS DE USO e DTOs — depende apenas de domain
│   │   │   ├── bibliotecaria/     # AnalisarPDF, CatalogarObra, ReindexarAcervo
│   │   │   ├── roteirizacao/      # LerRoteiro, LerUnidade, SalvarUnidade
│   │   │   ├── estudio_escrita/   # GerarUnidade, RevisarTrecho, AprovarBloco
│   │   │   └── shared/            # DTOs comuns, mapeadores, UnitOfWork de aplicação
│   │   ├── infrastructure/        # ADAPTADORES — implementam portas de domain/application
│   │   │   ├── qdrant/            # adaptador VectorStore (coleção bibliotecaria_obras, índices MatchText)
│   │   │   ├── filesystem/        # adaptador repositório em disco (./dados/fontes, ./dados/roteiros)
│   │   │   ├── nim/               # adaptador cliente NVIDIA NIM (OpenAI SDK: embeddings + chat)
│   │   │   ├── http_client/       # clientes BrasilAPI, Google Books, Open Library, ISNI SRU
│   │   │   ├── pdf/               # adaptador extração de texto de PDF
│   │   │   └── config/            # carregamento de .env e settings
│   │   ├── entrypoints/           # PONTO DE ENTRADA — depende de application
│   │   │   ├── fastapi/           # routers, dependências, middlewares, schemas Pydantic
│   │   │   │   ├── bibliotecaria.py   # POST /api/bibliotecaria/analisar-pdf, /catalogar, POST /reindexar
│   │   │   │   ├── roteirizacao.py    # GET/POST capítulos e unidades
│   │   │   │   ├── estudio_escrita.py # geração (SSE), revisão cirúrgica (SSE + Diff)
│   │   │   │   └── health.py          # GET /healthz, GET /
│   │   │   └── cli/                 # comandos administrativos (reindex via CLI)
│   │   └── main.py                # bootstrap: monta FastAPI, injeta adaptadores nas portas
│   ├── tests/
│   │   ├── unit/                  # domínio e aplicação (mock de adaptadores)
│   │   ├── integration/           # Qdrant real e disco real
│   │   └── acceptance/            # critérios de aceitação da Seção 8
│   └── Dockerfile
├── frontend/                      # React + TypeScript + Vite + TailwindCSS
│   ├── Dockerfile
│   ├── package.json
│   ├── src/
│   │   ├── pages/                 # BibliotecarIA, Estúdio de Escrita, seletor de modelos
│   │   ├── components/
│   │   ├── services/              # clientes HTTP + cliente SSE (EventSource)
│   │   ├── store/
│   │   └── main.tsx
│   └── tests/
└── dados/                         # bind mount do volume local (persistente)
    ├── fontes/<slug-autor>/<slug-obra>/   # PDF original + metadados.json
    └── roteiros/<roteiro>/<capitulo>/     # meta.yaml, unidades .md, .gerado.md
```

**Regras de camada (invariantes de arquitetura):**

1. `domain/` não importa nada de `application/`, `infrastructure/` ou `entrypoints/`.
2. `application/` importa apenas `domain/`.
3. `infrastructure/` importa `domain/` e `application/` (implementa portas e é acionada por casos de uso).
4. `entrypoints/` importa `application/`; o wiring de adaptadores de `infrastructure/` ocorre apenas no bootstrap (`main.py`).
5. Specs vivem em `specs/` na raiz (Markdown); frontend vive em `frontend/` na raiz.

---

## 4. Diagrama de dependências (Clean Architecture)

```mermaid
graph TD
    %% Camadas — setas apontam para dentro
    EN[entrypoints/ FastAPI + CLI] --> AP[application/ Casos de uso + DTOs]
    AP --> DO[domain/ Agregados + Entidades + Portas]
    IN[infrastructure/ Adaptadores Qdrant, FS, NIM, HTTP] --> DO
    IN --> AP
    EN -.-> IN[wiring de adaptadores no main.py]

    DO:::inner
    AP:::mid
    IN:::mid
    EN:::outer

    subgraph DO
        DB[Bibliotecaria: Obra, Chunk, Portas]
        DR[Roteirizacao: Roteiro, Unidade, Portas]
        DE[EstudioEscrita: SessaoEscrita, BlocoGerado, Portas]
        DS[Shared: Portas de infra, kernel]
    end

    subgraph IN
        IQ[Qdrant adaptador]
        IFS[Filesystem adaptador]
        INIM[NVIDIA NIM adaptador]
        IHTTP[HTTP clientes externos]
    end

    subgraph AP
        AB[Casos de uso Bibliotecaria]
        AR[Casos de uso Roteirizacao]
        AE[Casos de uso EstudioEscrita]
    end

    subgraph EN
        EB[Routers Bibliotecaria /api/bibliotecaria/*]
        ER[Routers Roteirizacao]
        EE[Routers EstudioEscrita SSE + Diff]
        EH[Health /healthz]
    end

    classDef inner fill:#e1f5e1,stroke:#2e7d32;
    classDef mid fill:#fff3e0,stroke:#ef6c00;
    classDef outer fill:#e3f2fd,stroke:#1565c0;
```

**Regra de dependência (invariante):** toda seta aponta para dentro. `domain/` não depende de nenhuma outra camada. `entrypoints/` depende de `application/` (e apenas faz wiring de `infrastructure/` no bootstrap). `infrastructure/` implementa as portas declaradas em `domain/`. Nenhuma camada externa vaza tipos concretos de infra (cliente Qdrant, `requests`, OpenAI SDK) para `domain/`.

---

## 5. Contrato `docker-compose.yml`

Conteúdo completo da especificação de infraestrutura (não é código de aplicação):

```yaml
services:
  qdrant:
    image: qdrant/qdrant:v1.13
    container_name: autoria-qdrant
    restart: unless-stopped
    ports:
      - "127.0.0.1:6333:6333"   # APENAS loopback; nunca 0.0.0.0
    volumes:
      - qdrant_storage:/qdrant/storage
    networks:
      - rede_autoria
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://localhost:6333/"]
      interval: 10s
      timeout: 5s
      retries: 10
      start_period: 30s

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: autoria-backend
    restart: unless-stopped
    depends_on:
      qdrant:
        condition: service_healthy
    ports:
      - "127.0.0.1:8000:8000"   # APENAS loopback
    volumes:
      - ./dados:/app/dados:rw
      - ./backend/.env:/app/.env:ro
    env_file:
      - .env
    environment:
      - QDRANT_HOST=qdrant        # nome do serviço na rede Docker interna
      - QDRANT_PORT=6333
      - QDRANT_COLLECTION=bibliotecaria_obras
      - PYTHONUNBUFFERED=1
    networks:
      - rede_autoria
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://127.0.0.1:8000/healthz"]
      interval: 15s
      timeout: 5s
      retries: 10
      start_period: 40s

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: autoria-frontend
    restart: unless-stopped
    depends_on:
      backend:
        condition: service_healthy
    ports:
      - "127.0.0.1:5173:5173"   # Vite dev server, APENAS loopback
    volumes:
      - ./frontend:/app
      - frontend_node_modules:/app/node_modules
    environment:
      - VITE_API_BASE_URL=http://127.0.0.1:8000
    networks:
      - rede_autoria
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://127.0.0.1:5173/"]
      interval: 15s
      timeout: 5s
      retries: 15
      start_period: 40s

networks:
  rede_autoria:
    driver: bridge

volumes:
  qdrant_storage:
  frontend_node_modules:
```

**Notas de contrato:**

- Todas as portas publicadas estão vinculadas a `127.0.0.1` (bind loopback). Nenhuma porta exposta em `0.0.0.0`.
- `qdrant` é alcançável pelo backend pelo nome do serviço (`qdrant:6333`) dentro da rede `rede_autoria`; o host acessa somente via `127.0.0.1:6333`.
- Variáveis do `.env` são injetadas via `env_file`; `QDRANT_HOST`/`QDRANT_PORT`/`QDRANT_COLLECTION` são sobrescritas explicitamente para o nome do serviço Docker.
- Volumes nomeados (`qdrant_storage`) e bind mount (`./dados`) garantem resiliência a `docker compose down`.

---

## 6. Contrato `.env` completo e comentado

Arquivo `.env` na raiz do repositório, injetado nos serviços via `env_file`. Valores de exemplo; substituir localmente conforme necessário.

```ini
# =====================================================================
# autorIA — contrato de variáveis de ambiente
# Lidas pelo backend (e, quando aplicável, pelo frontend via VITE_*).
# Valores de exemplo; .env não é versionado (.gitignore). .env.example
# é versionado sem segredos.
# =====================================================================

# --- Provedor NVIDIA NIM (OpenAI SDK compatível) ---
# Chave de API da NVIDIA NIM. Obrigatória.
NVIDIA_API_KEY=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

# URL base da API NVIDIA NIM (OpenAI SDK). Obrigatória.
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1

# Modelo fixo de embeddings da BibliotecarIA (baai/bge-m3 → 1024 dims). Obrigatório.
NVIDIA_EMBED_MODEL=baai/bge-m3

# Modelo fixo de catálogo da BibliotecarIA (sugestão de campos faltantes). Obrigatório.
NVIDIA_CATALOG_MODEL=meta/llama-3.1-8b-instruct

# Modelo padrão do seletor do Estúdio de Escrita. Obrigatório; deve constar de NVIDIA_WRITER_OPTIONS.
NVIDIA_WRITER_DEFAULT=meta/llama-3.3-70b-instruct

# Lista de modelos disponíveis no seletor exclusivo do Estúdio de Escrita (UI).
# Separados por vírgula. Obrigatório; NVIDIA_WRITER_DEFAULT deve estar incluído.
NVIDIA_WRITER_OPTIONS=meta/llama-3.3-70b-instruct,qwen/qwen3-235b-a22b,deepseek-ai/deepseek-v3.2

# --- Qdrant (vetor + payload de chunks) ---
# Host do Qdrant visível do backend. Dentro do Docker: nome do serviço qdrant.
QDRANT_HOST=qdrant
# Porta do Qdrant dentro da rede Docker.
QDRANT_PORT=6333
# Nome da coleção de obras da BibliotecarIA.
QDRANT_COLLECTION=bibliotecaria_obras

# --- Configuração de domínio (opcionais, com padrão) ---
# Dimensão dos vetores de embedding (baai/bge-m3 = 1024).
EMBED_DIM=1024
# Tamanho do chunk ao indexar uma obra (caracteres).
CHUNK_SIZE=1000
# Sobreposição entre chunks consecutivos (caracteres).
CHUNK_OVERLAP=150
# Nível de log do backend.
LOG_LEVEL=INFO
# Fuso horário da aplicação.
TZ=America/Sao_Paulo

# --- Frontend (Vite) ---
# URL base da API backend, acessível via loopback do host.
VITE_API_BASE_URL=http://127.0.0.1:8000
```

**Regras do contrato `.env`:**

1. Obrigatórias: `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `NVIDIA_EMBED_MODEL`, `NVIDIA_CATALOG_MODEL`, `NVIDIA_WRITER_DEFAULT`, `NVIDIA_WRITER_OPTIONS`, `QDRANT_HOST`, `QDRANT_PORT`, `QDRANT_COLLECTION`. A ausência de qualquer uma impede a inicialização do backend (validado na inicialização).
2. `NVIDIA_WRITER_DEFAULT` deve estar presente em `NVIDIA_WRITER_OPTIONS`.
3. `NVIDIA_WRITER_OPTIONS` é exclusivo do Estúdio de Escrita; a BibliotecarIA nunca usa modelos desta lista (modelos fixos `NVIDIA_EMBED_MODEL` / `NVIDIA_CATALOG_MODEL`).

---

## 7. Regras de domínio (invariantes) respeitadas nesta especificação

**Contexto Bibliotecaria:**

1. Etapa 1 `POST /api/bibliotecaria/analisar-pdf`: PDF + ISBN/ISNI opcional → extrai texto das primeiras páginas → detecta ISBN por regex → consulta APIs em cascata BrasilAPI ISBN → Google Books → Open Library → ISNI SRU (datas de nascimento/morte do autor) → `NVIDIA_CATALOG_MODEL` sugere **apenas** campos faltantes (`area_conhecimento`, `tema`, `posicao` [`a_favor`|`contra`|`neutro`], `resumo`) → retorna rascunho destacando campos vazios/incertos.
2. Etapa 2 `POST /api/bibliotecaria/catalogar`: arquivo temporário + metadados revisados/completados pelo autor → salva PDF e `metadados.json` em `./dados/fontes/<slug-autor>/<slug-obra>/` → fatia em chunks (`size=1000`, `overlap=150`) → gera embeddings → indexa no Qdrant com índices `MatchText` em `autor`, `obra`, `area_conhecimento` e `tema`.
3. Endpoint de reindexação do acervo inteiro a partir do disco (`./dados/fontes/**`).

**Contexto Roteirizacao:**

4. Capítulos gerenciados via `meta.yaml`; unidades granulares = um arquivo `.md` por parágrafo com frontmatter YAML: `id`, `tese`, `rag_query`, `temas_busca`, `fontes_prioritarias` [{`autor`, `obra_contem`}], `evidencias_obrigatorias`, `desenvolvimentos_obrigatorios`, `escopo_excluido`, `tamanho_esperado` e seção `# Instrução`.

**Contexto EstudioEscrita:**

5. Geração em streaming (SSE), unidade por unidade, com modelo selecionado no Estúdio (`NVIDIA_WRITER_OPTIONS`; default `NVIDIA_WRITER_DEFAULT`).
6. Injeção obrigatória no prompt: voz autoral (português do Brasil, tratamento "você"); regra dura anti-anacronismo (proibido atribuir a autores históricos fatos/tecnologias posteriores à morte, usando datas do ISNI/metadados); resumo das unidades anteriores (anti-repetição); trechos recuperados da BibliotecarIA (RAG); evidências obrigatórias; escopo excluído.
7. Quality Gate Determinístico (domínio): verifica cobertura de evidências e desenvolvimentos obrigatórios antes de aprovar o bloco (sem LLM).
8. Revisão Cirúrgica (pós-liberação): recebe trecho selecionado pelo autor + comando ("Aprofundar", "Reescrever", "Enxugar", "Checar Anacronismos" ou prompt livre) → transmite sugestão via SSE com Diff (Antes vs. Depois) → aceite ou descarte → salva estado atualizado em disco (`.gerado.md`).
9. BibliotecarIA e Estúdio de Escrita usam modelos distintos e isolados (fixos vs seletor dinâmico).

---

## 8. Critérios de aceitação (verificáveis por testes automatizados)

Testes de aceitação vivem em `backend/tests/acceptance/` (e `frontend/tests/` quando aplicável). Cada critério tem ID, descrição, como verificar e resultado esperado.

| ID | Critério | Como verificar (teste automatizado) | Resultado esperado |
|---|---|---|---|
| AC-01 | O compose sobe os 3 serviços | `docker compose up -d`; aguardar `docker compose ps` | 3 containers criados e em execução (qdrant, backend, frontend) |
| AC-02 | Healthchecks passam | `docker inspect` / `docker compose ps` → `status: healthy` para os 3 serviços | Todos reportam `healthy` dentro de `start_period` + retries |
| AC-03 | Backend responde em 127.0.0.1 | `GET http://127.0.0.1:8000/healthz` (ou `/docs`) a partir do host | HTTP 200; corpo com status `ok`; serviço vinculado a `127.0.0.1:8000` |
| AC-04 | Frontend responde em 127.0.0.1 | `GET http://127.0.0.1:5173/` a partir do host | HTTP 200; HTML do frontend; vinculado a `127.0.0.1:5173` |
| AC-05 | Qdrant aceita a coleção `bibliotecaria_obras` | Consulta Qdrant após o backend subir: coleção existe, vetores 1024 dims, payload inclui `obra_id`, `autor`, `obra`, `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao`, `regiao`, `resumo`, `texto` | Coleção criada; índice vetorial 1024 dims; payload com todos os campos listados; índices `MatchText` em `autor`, `obra`, `area_conhecimento`, `tema` |
| AC-06 | Apenas 127.0.0.1 exposto | Inspeção do `docker-compose.yml` e verificação de portas abertas no host | Nenhuma porta publicada em `0.0.0.0`; apenas loopback |
| AC-07 | Resiliência a `docker compose down` | `docker compose down` → `docker compose up -d` → verificar `./dados` intacto e coleção Qdrant preservada (volume nomeado) | Dados do disco e vetores no Qdrant sobrevivem ao ciclo down/up |
| AC-08 | `.env` válido e completo | Teste que lê `.env` e afirma presença de todas as variáveis obrigatórias da Seção 6; `NVIDIA_WRITER_DEFAULT` ∈ `NVIDIA_WRITER_OPTIONS` | Todas obrigatórias presentes; inclusão do default na lista de opções |
| AC-09 | Catálogo indexa e busca | `POST /api/bibliotecaria/catalogar` com PDF de teste → busca semântica no Qdrant retorna chunks da obra indexada | Chunks indexados; busca por `autor`/`obra` retorna resultados com payload completo |
| AC-10 | Reindexação do acervo a partir do disco | Execução de reindexação de `./dados/fontes/**` → todos os chunks reindexados na coleção | Acervo reindexado sem falhas; contagem de vetores condiz com os chunks do disco |
| AC-11 | Geração streaming SSE | `POST` de geração de unidade → stream SSE com eventos de token e fim | Stream SSE válido; texto respeita frontmatter da unidade; quality gate avaliado |
| AC-12 | Revisão cirúrgica com Diff | Envio de trecho + comando → SSE retorna sugestão com blocos `antes`/`depois`; aceite grava `.gerado.md` atualizado | Diff Antes vs. Depois entregue; arquivo `.gerado.md` reflete o aceite |

**Definition of Done da spec:** todos os critérios AC-01 a AC-12 passam em ambiente limpo. (Não usar `docker compose down -v` nos testes de resiliência, pois apagaria os volumes.)

---

## 9. Rastreabilidade com specs filhas

- `specs/03_spec_estudio_escrita.md` detalha entidades, quality gate, protocolo SSE e revisão cirúrgica do contexto EstudioEscrita (referenciado nas Seções 2.3 e 8).
- Specs futuras `specs/01_spec_bibliotecaria.md` e `specs/02_spec_roteirizacao.md` detalharão contratos de API, DTOs e fluxos dos contextos Bibliotecaria e Roteirizacao.

---

Fim da especificação. Este documento é auto-contido e inequívoco; não contém código de aplicação.