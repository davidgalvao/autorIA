# Spec 04 — Frontend React + TypeScript + Vite + TailwindCSS

**Projeto:** autorIA
**Contexto:** Interface web do autor — BibliotecarIA (catálogo), Gestor de Roteiros e Estúdio de Escrita
**Versão:** 1.0
**Status:** Especificação de frontend (sem implementação)
**Idioma:** Português do Brasil
**Arquivo:** `specs/04_spec_frontend_react.md`
**Consistência:** mantém os nomes de endpoints, DTOs, entidades e pastas de disco definidos em `specs/00_arquitetura_e_ddd.md`, `specs/01_spec_bibliotecaria.md`, `specs/02_spec_roteirizacao.md` e `specs/03_spec_estudio_escrita.md`

---

## 0. Resumo executivo

O frontend é um aplicativo web de página única (SPA) acessível exclusivamente via `127.0.0.1:<porta-frontend>` (loopback), servido pelo Vite em modo desenvolvimento e por build estático em produção. Consome o backend Python 3.12 + FastAPI na mesma origem (ou via proxy da porta do frontend) através de API REST e SSE (Server-Sent Events).

Não expõe chaves de API NVIDIA nem modelos da BibliotecarIA. A única superfície de IA do frontend é o seletor de modelo do Estúdio, alimentado por `GET /api/estudio/modelos` (valores de `NVIDIA_WRITER_OPTIONS` expostos pelo backend).

## 1. Arquitetura frontend

### 1.1 Stack

| Camada | Tecnologia | Versão mínima / contrato |
|--------|------------|--------------------------|
| Framework | React | 18+ |
| Linguagem | TypeScript | estrita (`tsc --noEmit` limpo) |
| Build / dev server | Vite | 5+ |
| Estilização | TailwindCSS | 3+ |
| Roteamento | React Router DOM | 6+ |
| Gerenciamento de estado | Zustand | lojas leves por contexto (veja 1.2) |
| Cliente HTTP | fetch nativo | wrapper tipado com base URL `VITE_API_BASE_URL` |
| Cliente SSE | EventSource nativo | wrapper tipado por tipo de evento |
| Testes | Vitest + React Testing Library | 1+ (veja Seção 4) |
| Lint | ESLint + TypeScript | regras do projeto |

### 1.2 Escolha de gerenciamento de estado: Zustand

**Decisão:** Zustand.

**Justificativa:**
- O frontend é uma SPA com três telas independentes (BibliotecarIA, Roteiros, Estúdio) que precisam de estado localizado (rascunho de catálogo, roteiro/união corrente, sessão de escrita, texto em streaming) sem a complexidade de reducers e actions do Redux.
- Zustand permite lojas tipadas por domínio, persistência opcional em `sessionStorage` (retomada de sessão de escrita ao recarregar) e reatividade granular, evitando re-render desnecessário do editor durante o streaming SSE.
- Não há necessidade de Context providers aninhados nem de boilerplate de React Context para cada dado de formulário.

### 1.3 Estrutura de diretórios (`frontend/`)

```text
frontend/                         # raiz do frontend (espelha entrypoints do backend)
├── index.html                    # entrada Vite (root #app)
├── vite.config.ts                # proxy /api -> VITE_API_BASE_URL
├── tsconfig.json                 # strict: true
├── tailwind.config.js            # tema autorIA (cores, breakpoints)
├── postcss.config.js
├── .env.example                  # VITE_API_BASE_URL=http://127.0.0.1:8000
├── src/
│   ├── main.tsx                  # bootstrap React + Router + providers
│   ├── App.tsx                   # rotas de nível superior
│   ├── domain/                   # tipos de domínio (DTOs tipados — Seção 3)
│   │   ├── obra.ts
│   │   ├── roteiro.ts
│   │   ├── unidade.ts
│   │   ├── sessao_escrita.ts
│   │   ├── modelo.ts
│   │   ├── sse.ts                # tipos de eventos SSE
│   │   └── error.ts              # erros de domínio do frontend
│   ├── application/              # casos de uso de frontend (services de API)
│   │   ├── bibliotecaria.service.ts
│   │   ├── roteiros.service.ts
│   │   └── estudio.service.ts
│   ├── infrastructure/           # adaptadores de transporte
│   │   ├── http.client.ts        # fetch wrapper (base URL, headers, tratamento de erro)
│   │   ├── sse.client.ts         # wrapper EventSource por tipo de evento
│   │   └── adapters/             # mapeamento DTO backend -> domínio frontend
│   ├── entrypoints/              # React (pages, components, rotas)
│   │   ├── pages/
│   │   │   ├── BibliotecariaPage.tsx
│   │   │   ├── RoteirosPage.tsx
│   │   │   ├── RoteiroDetalhePage.tsx
│   │   │   ├── EstudioPage.tsx
│   │   │   └── NotFoundPage.tsx
│   │   ├── components/
│   │   │   ├── common/           # Botao, Card, Input, TextArea, Select, Loading, Badge, Alert
│   │   │   ├── bibliotecaria/    # UploadPdf, RascunhoMetadados, ListaObras, BotaoReindexar
│   │   │   ├── roteiros/         # ListaRoteiros, CardRoteiro, CapituloEditor, UnidadeEditor, ListaUnidades
│   │   │   └── estudio/          # EditorTexto, SeletorModelo, StreamingTexto, QualityGate, DiffViewer, RevisaoCirurgica
│   │   └── router/
│   │       └── routes.tsx        # definição de rotas React Router
│   ├── store/                    # lojas Zustand
│   │   ├── useBibliotecariaStore.ts
│   │   ├── useRoteirosStore.ts
│   │   └── useEstudioStore.ts
│   ├── shared/
│   │   ├── constants.ts          # VITE_API_BASE_URL, rotas, enums de domínio
│   │   ├── utils.ts              # slug, formatadores, helpers de Diff
│   │   └── validators.ts         # validação de frontmatter (espelha R-UNI-01 a R-UNI-05)
│   └── tests/                    # Vitest (espelha src/)
│       ├── unit/
│       ├── components/
│       └── integration/
└── tests/                        # config Vitest (opcional, pode viver em src/tests)
```

### 1.4 Base URL e proxy

- `VITE_API_BASE_URL=http://127.0.0.1:8000` (definido em `.env` do backend e injetado no frontend via `env_file` no `docker-compose`, Seção 5 da spec 00).
- Em desenvolvimento, o Vite proxy encaminha `/api/*` para `VITE_API_BASE_URL`, evitando CORS e mantendo a mesma origem aparente ao navegador.
- Em produção, o build estático é servido e as chamadas vão diretamente para `VITE_API_BASE_URL`.

### 1.5 Cliente HTTP (fetch wrapper)

- Base URL configurada por `VITE_API_BASE_URL`.
- Todos os endpoints sob `/api/*`.
- Requisições com `Content-Type: application/json` por padrão; `multipart/form-data` para upload de PDF (`analisar-pdf`, `catalogar`).
- Tratamento centralizado de códigos de erro HTTP (Seção 3.5) com mensagens em português do Brasil.
- Retorna DTOs tipados do `domain/`; nunca vaza tipos brutos do `fetch` para as pages.

### 1.6 Cliente SSE (EventSource wrapper)

- Wrapper nativo `EventSource` com reconexão controlada (não reconexão automática infinita; encerra em `concluido` ou `erro`).
- Tipagem de eventos por endpoint:
  - `/api/estudio/gerar-unidade`: `iniciado`, `fragmento`, `qualitygate`, `concluido`, `erro`.
  - `/api/estudio/revisar-cirurgico`: `sugestao`, `concluido`.
- Exposição de callbacks/observáveis para as páginas renderizar texto crescendo, quality gate e Diff.

### 1.7 Estilização e responsividade

- TailwindCSS com tema autorIA (cores neutras + acento, breakpoints mobile-first).
- Breakpoint `md` para painéis laterais: abaixo de `md`, painéis se empilham / drawer; acima de `md`, layout de coluna fixa (navegação à esquerda, conteúdo ao centro, painel lateral direito no Estúdio).
- Componentes reutilizáveis em `src/entrypoints/components/common/`: `Botao`, `Card`, `Input`, `TextArea`, `Select`, `Loading`, `Badge`, `Alert`, `DiffViewer`.
- Nenhum framework de UI externo (sem Material, Bootstrap, etc.).

## 2. Telas e componentes

### 2.1 Tela 1: Box BibliotecarIA (Catalogação)

**Rota:** `/bibliotecaria`

**Fluxo:**
1. O autor faz upload de um PDF (input `type="file"`, aceita `.pdf`).
2. Campos opcionais: ISBN e ISNI (texto livre).
3. Botão "Analisar PDF" → `POST /api/bibliotecaria/analisar-pdf` (multipart/form-data com `file`, `isbn?`, `isni?`).
4. Exibe rascunho de metadados (`MetadadosCatalogo`) com destaque visual:
   - campos `preenchido`: borda normal / fundo suave.
   - campos `vazio`: borda de aviso (âmbar) + ícone de campo vazio.
   - campos `incerto`: ícone de dúvida + sugestão do modelo (se houver).
5. Campos editáveis pelo autor: `autor`, `obra`, `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao` (`a_favor`/`contra`/`neutro`), `regiao`, `resumo`.
6. Botão "Catalogar" → `POST /api/bibliotecaria/catalogar` (multipart/form-data com `arquivo` + `metadados` JSON). Ao sucesso (201), redireciona para lista de obras.
7. Botão "Reindexar Acervo" → `POST /api/bibliotecaria/reindexar` → exibe estatísticas (`obras_encontradas_no_disco`, `obras_processadas`, `chunks_indexados`, `pontos_na_colecao`, `erros`).
8. Lista de obras catalogadas (`GET /api/bibliotecaria/obras`) renderizada como cards com `obra_id`, `autor`, `obra`, `ano`, `status_catalogacao`, `chunks`.

**Componentes:** `UploadPdf`, `RascunhoMetadados`, `CampoMetadados` (com estados preenchido/vazio/incerto), `BotaoCatalogar`, `BotaoReindexar`, `ListaObras`, `CardObra`.

### 2.2 Tela 2: Gestor de Roteiros

**Rotas:** `/roteiros` (lista), `/roteiros/:id` (detalhe)

**Fluxo lista:**
- Lista de roteiros (`GET /api/roteiros`) renderizada como cards (`id`, `titulo`, `status`, `capitulos`, `unidades`, `unidades_pendentes`, `atualizado_em`).
- Botão "Novo roteiro" → formulário com `id` (slug), `slug_autor`, `slug_obra`, `titulo` → `POST /api/roteiros`.
- Card do roteiro linka para o detalhe.

**Fluxo detalhe (`/roteiros/:id`):**
- Detalhe do roteiro (`GET /api/roteiros/:id`) com capítulos e unidades (metadados, não corpo completo).
- Criar capítulo: `POST /api/roteiros/:id/capitulos` (`id`, `numero`, `titulo`) → grava `meta.yaml`.
- Criar unidade: `POST /api/roteiros/:id/capitulos/:capId/unidades` com frontmatter completo (`id`, `tese`, `rag_query`, `temas_busca`, `fontes_prioritarias`, `evidencias_obrigatorias`, `desenvolvimentos_obrigatorios`, `escopo_excluido`, `tamanho_esperado`, `instrucao`, `corpo?`).
- Editar capítulo (`meta.yaml`) e unidade (frontmatter + corpo) via `PUT /api/roteiros/:id/unidades/:unId`.
- "Continuar de onde parou" → `GET /api/roteiros/:id/proxima-unidade-pendente` → navega para a unidade corrente do Estúdio (a primeira sem `.gerado.md`).
- Visualizar unidade com `.gerado.md` (versão aprovada) — leitura de `conteudo_gerado`.

**Componentes:** `ListaRoteiros`, `CardRoteiro`, `NovoRoteiroForm`, `CapituloEditor`, `UnidadeEditor`, `ListaUnidades`, `BotaoContinuarOndeParou`.

### 2.3 Tela 3: Estúdio de Escrita

**Rota:** `/roteiros/:roteiroId/estudio/:unidadeId` (e `/roteiros/:roteiroId/estudio/corrente` para retomada)

**Fluxo:**
1. Editor de texto para a unidade corrente (textarea / rich-text leve com o corpo da unidade).
2. Seletor independente de modelo (dropdown) alimentado por `GET /api/estudio/modelos` (`NVIDIA_WRITER_OPTIONS`). Esse seletor é EXCLUSIVO do Estúdio e NÃO afeta a BibliotecarIA (modelos fixos `NVIDIA_EMBED_MODEL` / `NVIDIA_CATALOG_MODEL`).
3. Botão "Gerar unidade" → `POST /api/estudio/gerar-unidade` (SSE, body `{ roteiro_id, unidade_id, modelo_selecionado }`) → exibe texto crescendo em tempo real (eventos `fragmento`).
4. Quality Gate: exibir resultado (`APROVADO`/`REPROVADO`) e pendências se reprovado (evento `qualitygate`).
   - Se aprovado, salvar como `.gerado.md` (evento `concluido`) e liberar para revisão.
5. Revisão Cirúrgica:
   - Selecionar trecho do texto corrente.
   - Escolher comando: "Aprofundar", "Reescrever", "Enxugar", "Checar Anacronismos" ou prompt livre.
   - `POST /api/estudio/revisar-cirurgico` (SSE, body `{ roteiro_id, unidade_id, trecho_selecionado, comando, modelo_selecionado }`) → exibe sugestão via SSE (`sugestao`).
   - Diff (Antes vs. Depois) com botões "Aceitar" (substitui `.gerado.md`) e "Descartar" (mantém).

**Componentes:** `EditorTexto`, `SeletorModelo`, `StreamingTexto`, `QualityGate`, `DiffViewer`, `RevisaoCirurgica`, `BotaoAceitar`, `BotaoDescartar`.

## 3. Protocolo de integração com o backend

### 3.1 DTOs TypeScript (interfaces de domínio)

Todos em `src/domain/`. Nomes e campos espelham as specs de backend.

```ts
// obra.ts
export type Posicao = 'a_favor' | 'contra' | 'neutro';
export type StatusCatalogo = 'rascunho' | 'validado' | 'indexado' | 'erro';

export interface CampoCatalogo {
  valor: string | number | null;
  status: 'preenchido' | 'vazio' | 'incerto';
  confianca: number | null;
  sugestao_modelo: string | null;
  fonte: string | null;
  motivo_incerteza: string | null;
}

export interface MetadadosCatalogo {
  obra_id: string | null;
  campos: Record<string, CampoCatalogo>;
  campos_preenchidos: string[];
  campos_vazios: string[];
  campos_incertos: string[];
  sugestoes_catalogador: Record<string, string>;
  fontes_consultadas: Array<{ provedor: string; consulta: string; status: string }>;
  isni_datas: { nascimento: number | null; morte: number | null } | null;
  status_catalogacao: StatusCatalogo;
}

export interface Obra {
  obra_id: string;
  slug_autor: string;
  slug_obra: string;
  autor: string;
  obra: string;
  ano: number | null;
  isbn: string | null;
  isni: string | null;
  area_conhecimento: string | null;
  tema: string | null;
  posicao: Posicao | null;
  regiao: string | null;
  resumo: string | null;
  caminho_pdf: string | null;
  caminho_metadados: string | null;
  status_catalogacao: StatusCatalogo;
  chunks: number;
}

// roteiro.ts
export type StatusRoteiro = 'rascunho' | 'em_escrita' | 'pausado' | 'concluido';
export type StatusCapitulo = 'rascunho' | 'em_escrita' | 'concluido';

export interface FontePrioritaria {
  autor: string;
  obra_contem: string;
}

export interface Capitulo {
  id: string;
  numero: number;
  titulo: string;
  meta_yaml_path: string;
  status: StatusCapitulo;
  unidades: UnidadeResumo[];
  roteiro_id: string;
}

export interface UnidadeResumo {
  id: string;
  numero_ordem: number;
  tese: string;
  gerado_disponivel: boolean;
  tamanho_esperado: number;
}

export interface Roteiro {
  id: string;
  slug_autor: string;
  slug_obra: string;
  titulo: string;
  status: StatusRoteiro;
  capitulos: Capitulo[];
  unidades: number;
  unidades_pendentes: number;
  atualizado_em: string;
}

// unidade.ts
export interface UnidadeFrontmatter {
  id: string;
  tese: string;
  rag_query: string;
  temas_busca: string[];
  fontes_prioritarias: FontePrioritaria[];
  evidencias_obrigatorias: string[];
  desenvolvimentos_obrigatorios: string[];
  escopo_excluido: string[];
  tamanho_esperado: number;
}

export interface UnidadeDetalhe {
  roteiro_id: string;
  capitulo_id: string;
  unidade_id: string;
  frontmatter: UnidadeFrontmatter;
  instrucao: string;
  corpo: string;
  gerado_disponivel: boolean;
  conteudo_gerado: string | null;
  versao_gerado: number | null;
  caminho_arquivo: string;
  caminho_gerado: string | null;
}

export interface ProximaUnidadePendente {
  roteiro_id: string;
  unidade_pendente: UnidadeDetalhe | null;
  mensagem: string | null;
}

// sessao_escrita.ts
export type StatusSessao = 'aguardando' | 'gerando' | 'revisando' | 'aprovado' | 'descartado';

export interface SessaoEscrita {
  id: string;
  roteiro_id: string;
  unidade_id: string;
  modelo_selecionado: string;
  status: StatusSessao;
  texto_antes: string | null;
  texto_depois: string | null;
  created_em: string;
}

export interface QualityGateResultado {
  status: 'APROVADO' | 'REPROVADO';
  pendencias: string[];
  alertas: string[];
}

export interface BlocoGerado {
  unidade_id: string;
  texto: string;
  aprovado_em: string | null;
  modelo_usado: string;
  qualitygate_resultado: QualityGateResultado;
}

// modelo.ts
export interface ModelosDisponiveis {
  default: string;
  options: string[];
}

export interface ModeloDisponivel {
  valor: string;
  label: string;
  ehDefault: boolean;
}

// sse.ts
export type EventoGeracao = 'iniciado' | 'fragmento' | 'qualitygate' | 'concluido' | 'erro';
export type EventoRevisao = 'sugestao' | 'concluido';

export interface SseIniciado { unidade: string; modelo: string; timestamp: string; }
export interface SseFragmento { delta: string; }
export interface SseQualityGate { status: 'APROVADO' | 'REPROVADO'; pendencias: string[]; alertas: string[]; }
export interface SseConcluidoGeracao { texto_final_aprovado: string; unidade_id: string; }
export interface SseErro { mensagem: string; codigo: number; }
export interface SseSugestao { delta: string; }
export interface SseConcluidoRevisao { texto_antes: string; texto_depois: string; }

// error.ts
export interface ApiError {
  codigo: number;
  mensagem: string;      // amigável, pt-BR
  detalhe?: string;      // técnico opcional
  pendencias?: string[]; // quando 422 / quality gate
}
```

### 3.2 Endpoints consumidos

| # | Método | Path | Request | Response |
|---|--------|------|---------|----------|
| E1 | POST | `/api/bibliotecaria/analisar-pdf` | `multipart/form-data`: `file` (PDF), `isbn?`, `isni?` | `200` `{ obra_id, rascunho: MetadadosCatalogo, campos_preenchidos, campos_vazios, campos_incertos, sugestoes_catalogador, fontes_consultadas, isni_datas, status_catalogacao }` |
| E2 | POST | `/api/bibliotecaria/catalogar` | `multipart/form-data`: `arquivo` (PDF), `metadados` (JSON Obra) | `201` `{ obra_id, slug_autor, slug_obra, chunks_indexados, status, caminho_pdf, caminho_metadados }` |
| E3 | GET | `/api/bibliotecaria/obras` | — | `200` `{ obras: Obra[], total }` |
| E4 | POST | `/api/bibliotecaria/reindexar` | `application/json`: `{ limpar_colecao?: boolean }` | `200` `{ colecao, obras_encontradas_no_disco, obras_processadas, chunks_indexados, pontos_na_colecao, erros }` |
| E5 | POST | `/api/roteiros` | `application/json`: `{ id, slug_autor, slug_obra, titulo }` | `201` Roteiro |
| E6 | GET | `/api/roteiros` | — | `200` `{ roteiros: Roteiro[], total }` |
| E7 | GET | `/api/roteiros/:id` | — | `200` Roteiro (com capítulos e unidades resumidas) |
| E8 | POST | `/api/roteiros/:id/capitulos` | `application/json`: `{ id, numero, titulo }` | `201` Capitulo |
| E9 | POST | `/api/roteiros/:id/capitulos/:capId/unidades` | `application/json`: frontmatter completa + `instrucao` + `corpo?` | `201` `{ roteiro_id, capitulo_id, unidade }` |
| E10 | GET | `/api/roteiros/:id/unidades/:unId` | — | `200` UnidadeDetalhe |
| E11 | PUT | `/api/roteiros/:id/unidades/:unId` | `application/json`: campos opcionais do frontmatter / `instrucao` / `corpo` | `200` `{ atualizado_em, campos_atualizados }` |
| E12 | GET | `/api/roteiros/:id/proxima-unidade-pendente` | — | `200` ProximaUnidadePendente |
| E13 | POST | `/api/estudio/gerar-unidade` | `application/json`: `{ roteiro_id, unidade_id, modelo_selecionado }` | `text/event-stream` eventos `iniciado → fragmento* → qualitygate → (concluido \| erro)` |
| E14 | POST | `/api/estudio/revisar-cirurgico` | `application/json`: `{ roteiro_id, unidade_id, trecho_selecionado, comando, modelo_selecionado }` | `text/event-stream` eventos `sugestao* → concluido(texto_antes, texto_depois)` |
| E15 | GET | `/api/estudio/modelos` | — | `200` `{ default, options: string[] }` |

### 3.3 Tratamento de erros HTTP (mensagens pt-BR)

| Código | Situação | Mensagem amigável (frontend) |
|--------|----------|------------------------------|
| 400 | Requisição malformada / corpo inválido | "Requisição inválida. Verifique os dados informados e tente novamente." |
| 404 | Recurso não encontrado (roteiro, capítulo, unidade, obra) | "Não foi possível encontrar o item solicitado." |
| 409 | Conflito (id duplicado de roteiro/capítulo/unidade; tentativa de regeração sem revisão) | "Este item já existe. Use um identificador diferente." |
| 422 | Dados inválidos / frontmatter inválido / quality gate reprovado | "Os dados informados estão incompletos ou inválidos." (com pendências listadas quando aplicável) |
| 502 | NVIDIA NIM ou APIs externas indisponíveis | "Serviço de IA temporariamente indisponível. Tente novamente em instantes." |
| 503 | Qdrant ou filesystem indisponível | "Serviço temporariamente indisponível. Tente novamente em instantes." |

O wrapper HTTP mapeia toda resposta não-`2xx` para `ApiError` e nunca lança exceções não tratadas nas pages.

### 3.4 Isolamento de modelos (regras transversais)

- O seletor de modelo (`GET /api/estudio/modelos`) é exclusivo do Estúdio de Escrita.
- O frontend NÃO expõe `NVIDIA_EMBED_MODEL`, `NVIDIA_CATALOG_MODEL`, `NVIDIA_API_KEY` nem `NVIDIA_BASE_URL`.
- A BibliotecarIA (tela 1) nunca exibe nem permite escolher modelos de IA; usa modelos fixos definidos no backend.

## 4. Matriz de Testes Vitest

| ID | Componente/Tela | Cenário | Entrada | Mock (API/SSE) | Comportamento esperado | Critério de aceitação |
|----|-----------------|---------|---------|----------------|------------------------|-----------------------|
| VIT-01 | BibliotecariaPage / UploadPdf | Upload de PDF chama `analisar-pdf` e exibe rascunho | Arquivo PDF + ISBN opcional | Mock `POST /api/bibliotecaria/analisar-pdf` → 200 com `MetadadosCatalogo` | Chama endpoint com `file` (multipart) e renderiza rascunho com campos | Endpoint chamado uma vez; rascunho exibido na tela |
| VIT-02 | RascunhoMetadados | Campos vazios destacados no rascunho | Rascunho com `campos_vazios` e `campos_incertos` | — (dados diretos) | Campos `vazio` com borda de aviso; campos `incerto` com ícone de dúvida e sugestão do modelo | Destaque visual presente para cada campo vazio/incerto |
| VIT-03 | BibliotecariaPage | Catálogo salva e redireciona para lista de obras | Metadados revisados (autor+obra obrigatórios) | Mock `POST /api/bibliotecaria/catalogar` → 201 | Após sucesso, navega para `/bibliotecaria/obras` (ou lista renderizada) | Redirecionamento ocorra somente após 201; lista exibe a obra |
| VIT-04 | ListaRoteiros / CardRoteiro | Listagem de roteiros renderiza cards | — | Mock `GET /api/roteiros` → 200 com `{ roteiros: [...] }` | Cards com `id`, `titulo`, `status`, `capitulos`, `unidades`, `unidades_pendentes` | Todos os roteiros mockados renderizados; contagem confere |
| VIT-05 | UnidadeEditor / CapituloEditor | Criação de unidade com frontmatter válido | Todos os campos do frontmatter + `instrucao` | Mock `POST /api/roteiros/:id/capitulos/:capId/unidades` → 201 | Envia frontmatter completo; exibe resposta 201 e unidade na lista | Requisição com todos os campos obrigatórios; unidade criada |
| VIT-06 | SeletorModelo (Estúdio) | Seletor lista `NVIDIA_WRITER_OPTIONS` e não expõe modelos da BibliotecarIA | — | Mock `GET /api/estudio/modelos` → 200 `{ default, options }` | Dropdown preenchido com `options`; `default` pré-selecionado; nenhum modelo fixo da BibliotecarIA | `options` confere com o mock; `default` selecionado; ausência de `NVIDIA_EMBED_MODEL`/`NVIDIA_CATALOG_MODEL` |
| VIT-07 | StreamingTexto (Estúdio) | Streaming SSE exibe fragmentos em tempo real | `POST /api/estudio/gerar-unidade` | Mock SSE: `iniciado` → `fragmento` (vários deltas) → `qualitygate` APROVADO → `concluido` | Texto cresce à medida que deltas chegam; ordem de eventos respeitada | Texto final igual à concatenação dos deltas; `concluido` só após `qualitygate` |
| VIT-08 | QualityGate (Estúdio) | Quality gate aprovado exibe botão de salvar; reprovado exibe pendências | Texto gerado | Mock `qualitygate` `{ status, pendencias, alertas }` | APROVADO → botão "Salvar como .gerado.md" visível; REPROVADO → lista de pendências, sem botão de salvar | Visibilidade do botão e das pendências confere com o status |
| VIT-09 | RevisaoCirurgica (Estúdio) | Seleciona trecho + comando → exibe sugestão SSE | Trecho + comando ("Enxugar") | Mock SSE: `sugestao` (deltas) → `concluido { texto_antes, texto_depois }` | Sugestão exibida crescendo; Diff Antes vs. Depois renderizado | `texto_antes` e `texto_depois` exibidos no Diff |
| VIT-10 | DiffViewer (Estúdio) | Diff Antes vs. Depois renderizado corretamente | `texto_antes`, `texto_depois` | — (dados diretos) | Duas colunas (Antes / Depois) com o conteúdo respectivo | Conteúdo de cada coluna confere exatamente com os dados de entrada |
| VIT-11 | RevisaoCirurgica (Estúdio) | Aceite substitui `.gerado.md` na tela | Diff com ação "Aceitar" | Mock de atualização / persistência | Texto da tela substituído por `texto_depois`; revisão status `aceito` | Texto exibido igual a `texto_depois` após aceite |
| VIT-12 | RevisaoCirurgica (Estúdio) | Descarte mantém texto anterior | Diff com ação "Descartar" | — | Texto da tela permanece inalterado; revisão status `descartado` | Texto exibido igual ao `texto_antes` após descarte |
| VIT-13 | Roteiros / BotaoContinuarOndeParou | "Continuar de onde parou" navega para unidade sem `.gerado.md` | Roteiro com unidades mistas | Mock `GET /api/roteiros/:id/proxima-unidade-pendente` → 200 com unidade pendente | Navega para a unidade retornada (primeira sem `.gerado.md`) | Navegação para `unidade_id` correta; `null` quando não houver pendentes |
| VIT-14 | http.client / erro 502 | Erro 502 (NIM indisponível) exibe mensagem amigável | Requisição de geração | Mock SSE `erro { codigo: 502, mensagem }` | Exibe "Serviço de IA temporariamente indisponível..."; stream encerrado | Mensagem pt-BR exibida; nenhum texto parcial salvo |
| VIT-15 | QualityGate / erro 422 | Erro 422 (quality gate) exibe pendências de campo | Geração reprovada | Mock `422 { pendencias: [...] }` | Exibe lista de pendências; texto não salvo como `.gerado.md` | Pendências listadas; ausência de salvamento |
| VIT-16 | EstudioStore | Nenhuma chave de API NVIDIA exposta | — | — | Nenhuma variável/constante com `NVIDIA_API_KEY`, `NVIDIA_BASE_URL` no bundle de testes | Varredura estática de strings sensíveis retorna zero ocorrências |

Testes rodam com `vitest run`; mocks de API via `vi.fn` + interceptação de `fetch`; mocks de SSE via `EventSource` simulado.

## 5. Critérios de aceitação (frontend)

| ID | Critério | Como verificar |
|----|----------|----------------|
| AC-FE-01 | App roda em `http://127.0.0.1:<porta-frontend>` via Vite | `vite` (dev) / preview do build responde HTTP 200 em `127.0.0.1` |
| AC-FE-02 | Build de produção sem erros | `vite build` gera `dist/` com saída 0 |
| AC-FE-03 | Tipagem TypeScript estrita limpa | `tsc --noEmit` saída 0, `strict: true` |
| AC-FE-04 | Testes Vitest passam | `vitest run` saída 0; cobertura das telas de acordo com a matriz VIT-01 a VIT-16 |
| AC-FE-05 | Nenhuma chave de API NVIDIA exposta no frontend | Ausência de `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `NVIDIA_EMBED_MODEL`, `NVIDIA_CATALOG_MODEL` no código-fonte e no build; único contato com modelos do Estúdio via `GET /api/estudio/modelos` |
| AC-FE-06 | Responsividade mobile-first | Layout empilhado/drawer abaixo do breakpoint `md`; colunas acima de `md` |
| AC-FE-07 | Isolamento de modelos | Seletor de modelo só aparece no Estúdio; BibliotecarIA não expõe seletor nem modelos de IA |

---

Fim da especificação. Este documento é auto-contido, inequívoco e não contém código de implementação. Todos os contratos e critérios de aceitação são verificáveis por testes automatizados (Vitest).

**SPEC_04_CONCLUIDA: specs/04_spec_frontend_react.md escrita com 453 linhas**
