# Spec 01 — Bounded Context Bibliotecaria

**Projeto:** autorIA
**Contexto:** Bibliotecaria — Busca Catalográfica + Curadoria Humana em 2 Etapas
**Versão:** 1.0
**Status:** Especificação de domínio e contratos (sem implementação)
**Idioma:** Português do Brasil
**Arquivo:** `specs/01_spec_bibliotecaria.md`
**Consistência:** mantém os nomes de endpoints, entidades e portas definidos em `specs/00_arquitetura_e_ddd.md`

---

## 0. Resumo executivo

O bounded context `Bibliotecaria` é responsável pela ingestão, catálogo e indexação semântica de obras. Opera em duas etapas com curadoria humana entre elas:

- **Etapa 1** (`POST /api/bibliotecaria/analisar-pdf`): recebe um PDF (e ISBN/ISNI opcionais), extrai texto das primeiras páginas, detecta ISBN por regex, consulta APIs externas em cascata (BrasilAPI ISBN → Google Books → Open Library) e ISNI SRU para datas de nascimento/morte do autor, usa `NVIDIA_CATALOG_MODEL` **apenas** para sugerir campos faltantes (`area_conhecimento`, `tema`, `posicao`, `resumo`) e devolve um rascunho destacando campos preenchidos, vazios e incertos. Etapa 1 **não grava nada em disco nem no Qdrant**.
- **Etapa 2** (`POST /api/bibliotecaria/catalogar`): recebe o arquivo temporário e os metadados revisados/completados pelo autor; salva PDF e `metadados.json` em `./dados/fontes/<slug-autor>/<slug-obra>/`; fatia o texto em chunks (`size=1000`, `overlap=150`); gera embeddings de 1024 dimensões (`baai/bge-m3` via NVIDIA NIM) e indexa no Qdrant coleção `bibliotecaria_obras` com payload completo de cada chunk e índices `MatchText` em `autor`, `obra`, `area_conhecimento` e `tema`.
- **Reindexação** (`POST /api/bibliotecaria/reindexar`): varre `./dados/fontes/**` a partir do disco, lê o `metadados.json` de cada obra e reindexa todos os chunks no Qdrant de forma idempotente (não duplica pontos).

Não utiliza banco de dados relacional. A persistência é Qdrant (vetores + payload) + Filesystem (PDFs e `metadados.json`). Os modelos de IA são 100% NVIDIA NIM via OpenAI SDK com modelos fixos da BibliotecarIA (`NVIDIA_EMBED_MODEL` / `NVIDIA_CATALOG_MODEL`); o seletor `NVIDIA_WRITER_OPTIONS` do Estúdio nunca é usado neste contexto.

---

## 1. Escopo e limites do contexto

**Inclui:**
- Extração de texto de PDF e detecção de ISBN por regex.
- Consulta em cascata a catálogos externos (BrasilAPI, Google Books, Open Library) e ISNI SRU.
- Sugestão de campos faltantes via `NVIDIA_CATALOG_MODEL` (etapa 1).
- Montagem de rascunho catalográfico com flags de preenchimento, incerteza e confiança por campo.
- Salvar PDF e `metadados.json` no filesystem (etapa 2).
- Chunking (tamanho 1000, sobreposição 150), geração de embeddings 1024 dims e upsert no Qdrant com payload completo.
- Índices `MatchText` em `autor`, `obra`, `area_conhecimento`, `tema`.
- Reindexação idempotente do acervo a partir do disco.
- Listagem de obras catalogadas.

**Não inclui:**
- Geração de texto de unidades (pertence ao `EstudioEscrita`).
- Estrutura de roteiros, capítulos e unidades (pertence ao `Roteirizacao`).
- Uso de modelos de `NVIDIA_WRITER_OPTIONS` (exclusivo do Estúdio de Escrita).
- Qualquer banco relacional, ORM ou migration.

---

## 2. Glossário / linguagem ubíqua

| Termo | Significado |
|-------|-------------|
| Obra | Registro catalográfico de um livro, identificado por `obra_id`, com metadados completos e status de catalogação. |
| Slug | Identificador de caminho derivado de autor/título: `[a-z0-9]+(-[a-z0-9]+)*`, sem espaços nem acentos. Diretório de disco: `./dados/fontes/<slug-autor>/<slug-obra>/`. |
| Chunk | Fatia de texto de uma obra com vetor de 1024 dimensões e payload completo (todos os metadados da obra + texto do chunk). |
| Rascunho (Etapa 1) | Resultado transient de `analisar-pdf`: campos preenchidos, vazios e incertos, sugestões do modelo catalogador, confiança por campo. Não é persistido. |
| Catálogo definitivo (Etapa 2) | Obra com metadados revisados pelo autor, salva em disco e indexada no Qdrant. |
| FonteExterna | Registro de uma consulta a um provedor externo (BrasilAPI, Google Books, Open Library, ISNI SRU) com resposta bruta preservada e campo mapeado. |
| Cascata | Consulta ordenada de APIs externas para um ISBN; a primeira que responde com dados válidos vence; as subsequentes não são chamadas. |
| Índice MatchText | Índice de texto do Qdrant que permite busca por correspondência textual nos campos `autor`, `obra`, `area_conhecimento`, `tema`. |
| Status de catalogação | `rascunho` | `validado` | `indexado` | `erro`. |
| NVIDIA_CATALOG_MODEL | Modelo fixo de catálogo da BibliotecarIA (`meta/llama-3.1-8b-instruct`). Usado somente para sugerir campos faltantes da Etapa 1. |
| NVIDIA_EMBED_MODEL | Modelo fixo de embeddings da BibliotecarIA (`baai/bge-m3`, 1024 dimensões). |

---

## 3. Entidades de domínio

Todas as entidades abaixo são de domínio (pureza de regras de negócio), sem dependência de frameworks ou persistência. Atributos listados com tipo semântico; a escolha de tipo físico cabe à camada de aplicação.

### 3.1 Obra

Agregado raiz do contexto. Representa uma obra catalogada.

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| obra_id | identificador | Sim | UUID v4, imutável após criação. |
| slug_autor | slug | Sim | Derivado de `autor`. Diretório de disco: `./dados/fontes/<slug-autor>/...`. |
| slug_obra | slug | Sim | Derivado de `obra` (título). Diretório de disco: `.../<slug-obra>/`. |
| autor | texto (1..200) | Sim | Nome do autor. Não vazio. |
| obra | texto (1..200) | Sim | Título da obra. Não vazio. |
| ano | inteiro | Não | Ano de publicação; se presente, >= 0 e <= ano corrente. |
| isbn | texto | Não | ISBN-10 ou ISBN-13, forma canônica (apenas dígitos; hífens removidos). |
| isni | texto | Não | Identificador ISNI (ISO 27729): 15 dígitos + dígito verificador (0-9 ou X). |
| area_conhecimento | texto | Não | Área de conhecimento; sugerida pelo `NVIDIA_CATALOG_MODEL`, confirmada pelo autor. |
| tema | texto | Não | Tema da obra; sugerido pelo `NVIDIA_CATALOG_MODEL`, confirmado pelo autor. |
| posicao | enum | Não | `a_favor` \| `contra` \| `neutro`. Default: `neutro` quando ausente. |
| regiao | texto | Não | Região geográfica associada à obra. |
| resumo | texto | Não | Resumo da obra; sugerido pelo `NVIDIA_CATALOG_MODEL`, confirmado pelo autor. |
| caminho_pdf | caminho | Não | Preenchido na Etapa 2: `./dados/fontes/<slug-autor>/<slug-obra>/<arquivo>.pdf`. |
| caminho_metadados | caminho | Não | Preenchido na Etapa 2: `./dados/fontes/<slug-autor>/<slug-obra>/metadados.json`. |
| status_catalogacao | enum | Sim | `rascunho` \| `validado` \| `indexado` \| `erro`. Inicial: `rascunho`. |

**Regras de domínio da Obra:**

- **R-OB-01.** `autor` e `obra` são obrigatórios e não vazios. Sem eles a entidade é inválida.
- **R-OB-02.** `slug_autor` e `slug_obra` são derivados determinísticos de `autor` e `obra` por slugificação. O par `(slug_autor, slug_obra)` identifica unicamente o diretório da obra em `./dados/fontes/`.
- **R-OB-03.** `isbn`, quando presente, deve validar no formato ISBN-10 ou ISBN-13.
- **R-OB-04.** `isni`, quando presente, deve seguir ISO 27729 (15 dígitos + dígito verificador).
- **R-OB-05.** `posicao`, quando presente, deve ser um de `a_favor`, `contra`, `neutro`.
- **R-OB-06.** Um novo rascunho nasce sempre com `status_catalogacao == rascunho`.
- **R-OB-07.** Transições de status: `rascunho` → `validado` (autor completa metadados na Etapa 2); `validado` → `indexado` (indexação Qdrant concluída com sucesso); qualquer falha crítica → `erro`; de `erro` pode voltar a `rascunho` por nova análise.

### 3.2 Chunk

Entidade filha de `Obra`. Representa uma fatia de texto indexada.

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| chunk_id | identificador | Sim | Determinístico (derivado de `obra_id` + posição ordinal) para garantir idempotência no upsert. |
| obra_id | identificador | Sim | Referencia a `Obra` existente. |
| posicao | inteiro >= 1 | Sim | Posição ordinal do chunk dentro do texto da obra (1-based, sem lacunas). |
| texto | texto não vazio | Sim | Conteúdo do chunk. Tamanho <= 1000 caracteres (exceto o último, que pode ser menor). |
| vetor | lista de 1024 float | Sim | Embedding gerado por `baai/bge-m3`. Exatamente 1024 dimensões. |
| payload | objeto | Sim | Payload completo: `obra_id`, `autor`, `obra`, `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao`, `regiao`, `resumo`, `texto`. |

**Regras de domínio do Chunk:**

- **R-CH-01.** `chunk_id` é único por `(obra_id, posicao)`. Upsert com mesmo `chunk_id` substitui o ponto existente (não duplica).
- **R-CH-02.** `vetor` deve ter exatamente 1024 dimensões.
- **R-CH-03.** `posicao` começa em 1 e incrementa de 1 em 1 sem lacunas dentro de uma mesma obra.
- **R-CH-04.** `texto` não vazio. Chunks vazios são descartados antes da geração de embedding.

### 3.3 MetadadosCatalogo

DTO transient de domínio da Etapa 1. Não é agregado persistido.

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| obra_id | identificador | Não | Gerado no início da análise; presente quando conhecido. |
| campos | mapa | Sim | Chave = nome do campo (`autor`, `obra`, `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao`, `regiao`, `resumo`). Valor = `{valor, status, confianca, sugestao_modelo, fonte}`. |
| status do campo | enum | Sim | `preenchido` \| `vazio` \| `incerto`. |
| confianca | decimal | Não | Quando presente, no intervalo [0, 1]. |
| sugestao_modelo | texto | Não | Sugestão do `NVIDIA_CATALOG_MODEL` para campos faltantes/incertos. |
| campos_preenchidos | lista de texto | Sim | Nomes dos campos com status `preenchido`. |
| campos_vazios | lista de texto | Sim | Nomes dos campos com status `vazio`. |
| campos_incertos | lista de texto | Sim | Nomes dos campos com status `incerto`. |
| sugestoes_catalogador | mapa | Sim | Sugestões do modelo apenas para campos faltantes (`area_conhecimento`, `tema`, `posicao`, `resumo`). |
| fontes_consultadas | lista | Sim | Itens `{provedor, consulta, status}`. |
| isni_datas | objeto | Não | `{nascimento: int|null, morte: int|null}` obtido via ISNI SRU. |

**Regras de domínio do MetadadosCatalogo:**

- **R-MC-01.** Campo com status `incerto` deve indicar motivo da incerteza ou trazer `sugestao_modelo`.
- **R-MC-02.** `confianca`, quando presente, deve estar em [0, 1].
- **R-MC-03.** `NVIDIA_CATALOG_MODEL` sugere apenas campos com status `vazio` ou `incerto`. Nunca sobrescreve campo `preenchido` por fonte externa ou pelo autor.

### 3.4 FonteExterna

Entidade de domínio que registra uma consulta a provedor externo.

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| provedor | enum | Sim | `brasilapi` \| `googlebooks` \| `openlibrary` \| `isni_sru`. |
| consulta | texto | Sim | ISBN, ISNI ou nome do autor consultado. |
| resposta_bruta | objeto (JSON) | Sim | Resposta íntegra da API externa, preservada sem filtragem. |
| campo_mapeado | texto | Não | Campo do catálogo preenchido com essa resposta (ex: `autor`, `obra`, `ano`). |
| status | enum | Sim | `sucesso` \| `nao_encontrado` \| `falha`. |
| tempo_resposta_ms | inteiro >= 0 | Sim | Tempo da consulta. |
| timestamp | timestamp | Sim | Instante da consulta. |

**Regras de domínio da FonteExterna:**

- **R-FE-01.** `resposta_bruta` é preservada integralmente para auditoria e re-mapeamento posterior.
- **R-FE-02.** Na cascata de ISBN, a primeira consulta com status `sucesso` encerra a cascata.

### 3.5 Regras de domínio transversais (invariantes)

- **R-BIB-01.** Slugs são gerados de forma determinística a partir de `autor` e `obra`; o diretório `./dados/fontes/<slug-autor>/<slug-obra>/` é único por obra.
- **R-BIB-02.** Etapa 1 (`AnalisarObraPrevia`) nunca grava PDF nem `metadados.json` em disco e nunca insere pontos no Qdrant.
- **R-BIB-03.** Etapa 2 (`CatalogarObraNoRag`) grava PDF e `metadados.json` em disco **antes** de qualquer indexação no Qdrant.
- **R-BIB-04.** Cada ponto indexado no Qdrant deve ter vetor de 1024 dimensões e payload completo do chunk.
- **R-BIB-05.** Índices `MatchText` são mantidos em `autor`, `obra`, `area_conhecimento` e `tema`.
- **R-BIB-06.** Modelos fixos da BibliotecarIA: `NVIDIA_EMBED_MODEL=baai/bge-m3` (embeddings, 1024 dims) e `NVIDIA_CATALOG_MODEL=meta/llama-3.1-8b-instruct` (catálogo). Este contexto nunca usa `NVIDIA_WRITER_OPTIONS`.

---

## 4. Portas (interfaces de domínio)

Cada porta é declarada com suas operações, contrato semântico de entrada/saída e o mapeamento com os nomes de porta de `specs/00_arquitetura_e_ddd.md`.

### 4.1 IPdfExtractor

Mapeamento spec 00: `IPortoExtraicaoPDF` + `IPortoDetectaISBN`.

Extrai texto de PDF e detecta ISBN por regex.

| Operação | Entrada | Saída (contrato) |
|----------|---------|------------------|
| extrair_texto_paginas | arquivo PDF, limite de páginas | `{texto, paginas_lidas, isbns_detectados: [texto]}` |
| validar_pdf | arquivo PDF | `{valido: booleano, motivo: texto\|null}` |

### 4.2 IClienteBibliotecaExterna

Mapeamento spec 00: `IPortoConsultaCatalogoExterno` + `IPortoConsultaISNI`.

Consulta catálogos externos em cascata e ISNI SRU.

| Operação | Entrada | Saída (contrato) |
|----------|---------|------------------|
| consultar_isbn_cascata | ISBN | `{dados_unificados: {autor, obra, ano, isbn, isni?}, fonte_vencedora: provedor, consultas: [FonteExterna]}`. Primeira resposta válida vence (BrasilAPI → Google Books → Open Library). Se todas falharem, exceção de domínio (mapeada a HTTP 502). |
| consultar_isni_sru | ISNI ou nome do autor | `{nascimento: inteiro\|null, morte: inteiro\|null, fonte: isni_sru, resposta_bruta: objeto}` |

### 4.3 ICatalogoModel

Mapeamento spec 00: `IPortoSugerirCamposFaltantes`.

Sugestão de campos faltantes via `NVIDIA_CATALOG_MODEL`.

| Operação | Entrada | Saída (contrato) |
|----------|---------|------------------|
| sugerir_campos_faltantes | lista de campos faltantes/incertos + contexto de texto | `{campo: {valor_sugerido, confianca}}` apenas para os campos pedidos (`area_conhecimento`, `tema`, `posicao`, `resumo`). Nunca sugere campos já preenchidos. |

### 4.4 IEmbeddingModel

Mapeamento spec 00: `IPortoGeradorEmbedding`.

Geração de vetores de embedding com `baai/bge-m3` (1024 dims).

| Operação | Entrada | Saída (contrato) |
|----------|---------|------------------|
| gerar_vetor | texto | vetor de exatamente 1024 números de ponto flutuante |
| dimensao | — | inteiro `1024` |

### 4.5 IQdrantPort

Mapeamento spec 00: `IPortoVectorStore`.

Acesso ao Qdrant: coleção `bibliotecaria_obras`, vetores + payload, índices `MatchText`.

| Operação | Entrada | Saída (contrato) |
|----------|---------|------------------|
| garantir_colecao | nome da coleção, dimensão | coleção existente com a dimensão esperada |
| criar_indices_matchtext | lista de campos | índices `MatchText` criados em `autor`, `obra`, `area_conhecimento`, `tema` |
| upsert_pontos | lista de `{id, vetor, payload}` | pontos inseridos ou substituídos por `id` (idempotente; sem duplicação) |
| buscar_por_texto | texto, filtros opcionais, limite | lista de pontos com payload completo e score |
| deletar_colecao | nome da coleção | coleção removida |
| contar_pontos | — | inteiro (número de pontos na coleção) |

### 4.6 IArquivoPort

Mapeamento spec 00: `IPortoRepositorioObras`.

Acesso ao filesystem em `./dados/fontes/<slug-autor>/<slug-obra>/`.

| Operação | Entrada | Saída (contrato) |
|----------|---------|------------------|
| salvar_pdf | slug_autor, slug_obra, bytes do PDF | caminho do PDF salvo |
| salvar_metadados | slug_autor, slug_obra, objeto JSON | caminho do `metadados.json` salvo |
| ler_metadados | slug_autor, slug_obra | objeto JSON dos metadados da obra |
| listar_acervo | — | lista de `{slug_autor, slug_obra, caminho_pdf, caminho_metadados}` |
| ler_pdf_arquivo | caminho do arquivo | bytes do PDF |

---

## 5. Adaptadores (infrastructure)

Cada adaptador implementa exatamente uma porta de domínio. Tecnologias citadas são exemplos de implementação; o contrato é o da porta.

### 5.1 PdfExtractorAdapter

Implementa `IPdfExtractor`. Biblioteca Python de leitura de PDF (ex: `pypdf` ou `PyMuPDF`). Extrai texto das primeiras `N` páginas (limite configurável, padrão 10 para Etapa 1; todas as páginas para Etapa 2). Aplica regex de ISBN (ISBN-10 e ISBN-13) sobre o texto extraído para `isbns_detectados`. Detecta PDF corrompido ou inválido em `validar_pdf`.

### 5.2 BrasilApiIsbnAdapter, GoogleBooksAdapter, OpenLibraryAdapter

Implementam `IClienteBibliotecaExterna` (consulta de ISBN). Clientes HTTP com timeout (ex: 10 s) e retry (ex: 2 tentativas com backoff).

- `BrasilApiIsbnAdapter`: `GET https://brasilapi.com.br/api/isbn/v1/{isbn}`; mapeia título, autores, editora, ano para campos do catálogo.
- `GoogleBooksAdapter`: `GET https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}`; mapeia `volumeInfo`.
- `OpenLibraryAdapter`: `GET https://openlibrary.org/isbn/{isbn}.json`; mapeia `title`, `authors`, `publish_date`.

### 5.3 IsniSruAdapter

Implementa `IClienteBibliotecaExterna` (consulta ISNI). Cliente HTTP com timeout e retry. Consulta ISNI SRU por ISNI ou nome do autor; extrai datas de nascimento/morte do autor; preserva `resposta_bruta` da resposta SRU.

### 5.4 Cascata de ISBN (comportamento do cliente composto)

A orquestração da cascata segue a ordem fixa: **BrasilAPI → Google Books → Open Library**. Regras:

- Timeout por consulta; erro de rede ou timeout **não encerra** a cascata: prossegue para o próximo provedor.
- Primeira resposta com status `sucesso` e dados mapeáveis vence; os provedores seguintes não são consultados.
- Se todos retornarem `falha` ou `nao_encontrado`, lança exceção de domínio (mapeada a HTTP 502 na camada de entrada).

### 5.5 NvidiaCatalogModelAdapter

Implementa `ICatalogoModel`. OpenAI SDK apontando para `NVIDIA_BASE_URL`, modelo `NVIDIA_CATALOG_MODEL` (`meta/llama-3.1-8b-instruct`), temperatura baixa (ex: 0,2), resposta estruturada em JSON. Recebe apenas os campos faltantes/incertos e retorna `valor_sugerido` + `confianca` por campo. Nunca é invocado para campos já preenchidos.

### 5.6 NvidiaEmbeddingAdapter

Implementa `IEmbeddingModel`. OpenAI SDK apontando para `NVIDIA_BASE_URL`, modelo `NVIDIA_EMBED_MODEL` (`baai/bge-m3`). Gera vetores de exatamente 1024 dimensões. Pode ser chamado por chunk ou em lote.

### 5.7 QdrantAdapter

Implementa `IQdrantPort`. Cliente Qdrant conectado a `QDRANT_HOST:QDRANT_PORT`, coleção `bibliotecaria_obras`. Cria coleção com vetores de 1024 dimensões (distância cosine) se inexistente. Garante índices `MatchText` em `autor`, `obra`, `area_conhecimento` e `tema`. `upsert_pontos` é idempotente por `chunk_id` (substitui ponto existente). `buscar_por_texto` retorna pontos com payload completo. `deletar_colecao` usado para reindexação total quando solicitado.

### 5.8 ArquivoLocalAdapter

Implementa `IArquivoPort`. Diretório base `./dados/fontes/<slug-autor>/<slug-obra>/`. Salva o PDF original e `metadados.json`; lê `metadados.json`; lista o acervo varrendo diretórios de obras em disco; lê PDF de arquivo temporário para reindexação.

---

## 6. Casos de uso (Application)

Camada de aplicação: orquestradores que dependem apenas do `domain/`. Sem código de framework.

### 6.1 AnalisarObraPrevia (Etapa 1 — rascunho catalográfico)

**Propósito.** Receber um PDF e ISBN/ISNI opcionais e retornar um rascunho de catálogo destacando campos preenchidos, vazios e incertos, com sugestões do modelo catalogador apenas para campos faltantes.

**Entrada:** `{arquivo_pdf: UploadFile, isbn?: texto, isni?: texto}`.

**Saída:** `MetadadosCatalogo` + `{campos_preenchidos, campos_vazios, campos_incertos, sugestoes_catalogador, fontes_consultadas, isni_datas}`.

**Fluxo:**

1. `IPdfExtractor.validar_pdf(arquivo_pdf)`. Se inválido/corrompido → exceção de domínio (HTTP 400).
2. `IPdfExtractor.extrair_texto_paginas(arquivo_pdf, limite_paginas)` (padrão: primeiras 10 páginas).
3. Se `isbn` não informado, usar o primeiro ISBN válido de `isbns_detectados` da extração.
4. `IClienteBibliotecaExterna.consultar_isbn_cascata(isbn)` (BrasilAPI → Google Books → Open Library). Se todas falharem → exceção de domínio (HTTP 502). Campos retornados pela fonte vencedora entram como `preenchido`, com alta confiança e a fonte registrada.
5. Se `isni` informado (ou obtido na resposta externa), `IClienteBibliotecaExterna.consultar_isni_sru(isni)` → `nascimento`/`morte` do autor.
6. Montar `MetadadosCatalogo`: cada campo recebe status `preenchido` / `vazio` / `incerto` com `confianca`; registrar `fontes_consultadas`.
7. `ICatalogoModel.sugerir_campos_faltantes` **apenas** para os campos entre `{area_conhecimento, tema, posicao, resumo}` que estejam `vazio` ou `incerto`. Resultado armazenado em `sugestoes_catalogador` (não substitui valores preenchidos).
8. Retornar o rascunho. Não gravar em disco nem no Qdrant.

**Regras:** R-BIB-02, R-MC-03, R-FE-02.

### 6.2 CatalogarObraNoRag (Etapa 2 — catálogo definitivo)

**Propósito.** Persistir a obra revisada pelo autor em disco e indexá-la no Qdrant com embeddings.

**Entrada:** `{caminho_arquivo_temporario_pdf, metadados_revisados: objeto de Obra completo}`.

**Saída:** `{obra_id, slug_autor, slug_obra, chunks_indexados, status, caminho_pdf, caminho_metadados}`.

**Fluxo:**

1. Validar campos obrigatórios `autor` e `obra` dos metadados revisados. Ausentes ou vazios → exceção de domínio (HTTP 422).
2. Gerar `slug_autor` e `slug_obra` por slugificação. Diretório de destino: `./dados/fontes/<slug-autor>/<slug-obra>/`.
3. `IArquivoPort.salvar_pdf` e `IArquivoPort.salvar_metadados` (gravação em disco **antes** da indexação).
4. `IPdfExtractor.extrair_texto_paginas` sobre o PDF salvo (todas as páginas) para obter o texto completo da obra.
5. Chunking: `size=1000`, `overlap=150` caracteres. Cada chunk recebe `posicao` ordinal (1..N) e `chunk_id` determinístico de `(obra_id, posicao)`.
6. `IEmbeddingModel.gerar_vetor(texto)` para cada chunk → vetor de 1024 dims.
7. `IQdrantPort.upsert_pontos` com vetor + payload completo (`obra_id`, `autor`, `obra`, `ano`, `isbn`, `isni`, `area_conhecimento`, `tema`, `posicao`, `regiao`, `resumo`, `texto`). Índices `MatchText` garantidos em `autor`, `obra`, `area_conhecimento`, `tema`.
8. `status_catalogacao` da Obra = `indexado`. Se o Qdrant falhar → `erro` (HTTP 503); o PDF e `metadados.json` já gravados em disco permanecem.

**Regras:** R-BIB-03, R-BIB-04, R-BIB-05, R-CH-01 a R-CH-04.

### 6.3 ReindexarAcervo

**Propósito.** Reindexar todo o acervo a partir do disco (`./dados/fontes/**`) no Qdrant, de forma idempotente.

**Entrada:** `{limpar_colecao?: booleano}` (default `false`).

**Saída:** estatísticas `{obras_encontradas_no_disco, obras_processadas, chunks_indexados, pontos_na_colecao, erros: [{obra, motivo}]}`.

**Fluxo:**

1. `IArquivoPort.listar_acervo()` → obras encontradas em disco.
2. Se `limpar_colecao == true`: `IQdrantPort.deletar_colecao`, `garantir_colecao` (vetores 1024) e `criar_indices_matchtext`.
3. Para cada obra em disco:
   - ler `metadados.json` via `IArquivoPort.ler_metadados`;
   - re-extrair texto completo do PDF salvo no diretório da obra;
   - re-chunkear (size=1000, overlap=150) e re-gerar embeddings (1024 dims);
   - `upsert_pontos` idempotente por `chunk_id` → não duplica pontos.
4. Retornar estatísticas. Erros por obra são registrados em `erros` e não interrompem o processamento das demais.

**Regras:** R-BIB-04, R-BIB-05, R-CH-01 (idempotência).

---

## 7. Contratos da API

Todos os endpoints vivem sob `http://127.0.0.1:8000` (backend), vinculado apenas a loopback (conforme `specs/00_arquitetura_e_ddd.md`).

### 7.1 POST /api/bibliotecaria/analisar-pdf

**Descrição.** Etapa 1: retorna rascunho catalográfico a partir de um PDF.

**Content-Type da requisição:** `multipart/form-data`.

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| file | arquivo (PDF) | Sim | PDF da obra a analisar. |
| isbn | texto | Não | ISBN informado pelo autor. Se ausente, detecção por regex no texto extraído. |
| isni | texto | Não | ISNI do autor informado pelo autor. |

**Resposta 200 (application/json):**

```json
{
  "obra_id": "550e8400-e29b-41d4-a716-446655440000",
  "rascunho": {
    "autor": { "valor": "Machado de Assis", "status": "preenchido", "confianca": 0.95, "fonte": "brasilapi" },
    "obra": { "valor": "Dom Casmurro", "status": "preenchido", "confianca": 0.95, "fonte": "brasilapi" },
    "ano": { "valor": 1899, "status": "preenchido", "confianca": 0.8, "fonte": "brasilapi" },
    "isbn": { "valor": "9788535916247", "status": "preenchido", "confianca": 1.0, "fonte": "detecao_regex" },
    "isni": { "valor": null, "status": "vazio", "confianca": null },
    "area_conhecimento": { "valor": null, "status": "incerto", "confianca": null, "sugestao_modelo": "Literatura", "motivo_incerteza": "campo ausente nas fontes externas" },
    "tema": { "valor": null, "status": "incerto", "confianca": null, "sugestao_modelo": "Realismo, casamento, ciúmes", "motivo_incerteza": "campo ausente nas fontes externas" },
    "posicao": { "valor": null, "status": "vazio", "confianca": null, "sugestao_modelo": "neutro" },
    "regiao": { "valor": null, "status": "vazio", "confianca": null },
    "resumo": { "valor": null, "status": "incerto", "confianca": null, "sugestao_modelo": "...", "motivo_incerteza": "campo ausente nas fontes externas" }
  },
  "campos_preenchidos": ["autor", "obra", "ano", "isbn"],
  "campos_vazios": ["isni", "posicao", "regiao"],
  "campos_incertos": ["area_conhecimento", "tema", "resumo"],
  "sugestoes_catalogador": {
    "area_conhecimento": "Literatura",
    "tema": "Realismo, casamento, ciúmes",
    "posicao": "neutro",
    "resumo": "..."
  },
  "fontes_consultadas": [
    { "provedor": "brasilapi", "consulta": "isbn:9788535916247", "status": "sucesso" }
  ],
  "isni_datas": { "nascimento": null, "morte": null },
  "status_catalogacao": "rascunho"
}
```

**Erros:** 400 (PDF inválido/corrompido); 502 (falha em APIs externas ou NVIDIA NIM); 422 (requisição multipart malformada).

### 7.2 POST /api/bibliotecaria/catalogar

**Descrição.** Etapa 2: salva PDF + metadados revisados em disco e indexa a obra no Qdrant.

**Content-Type da requisição:** `multipart/form-data`.

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| arquivo | arquivo (PDF temporário) | Sim | PDF da obra. |
| metadados | texto (JSON) | Sim | Objeto `Obra` revisado/completado pelo autor (autor e obra obrigatórios). |

**Resposta 201 (application/json):**

```json
{
  "obra_id": "550e8400-e29b-41d4-a716-446655440000",
  "slug_autor": "machado-de-assis",
  "slug_obra": "dom-casmurro",
  "chunks_indexados": 23,
  "status": "indexado",
  "caminho_pdf": "./dados/fontes/machado-de-assis/dom-casmurro/dom-casmurro.pdf",
  "caminho_metadados": "./dados/fontes/machado-de-assis/dom-casmurro/metadados.json"
}
```

**Erros:** 422 (metadados incompletos: `autor` ou `obra` ausentes/vazios; slug inválido); 503 (Qdrant indisponível na indexação — o PDF e `metadados.json` já gravados em disco permanecem).

### 7.3 GET /api/bibliotecaria/obras

**Descrição.** Lista obras catalogadas (leitura primária do filesystem; enriquecida com dados do Qdrant quando disponível).

**Resposta 200 (application/json):**

```json
{
  "obras": [
    {
      "obra_id": "550e8400-e29b-41d4-a716-446655440000",
      "slug_autor": "machado-de-assis",
      "slug_obra": "dom-casmurro",
      "autor": "Machado de Assis",
      "obra": "Dom Casmurro",
      "ano": 1899,
      "isbn": "9788535916247",
      "isni": null,
      "area_conhecimento": "Literatura",
      "tema": "Realismo, casamento, ciúmes",
      "posicao": "neutro",
      "regiao": "Brasil",
      "status_catalogacao": "indexado",
      "chunks": 23,
      "caminho_pdf": "./dados/fontes/machado-de-assis/dom-casmurro/dom-casmurro.pdf",
      "caminho_metadados": "./dados/fontes/machado-de-assis/dom-casmurro/metadados.json"
    }
  ],
  "total": 1
}
```

**Erros:** 503 (Qdrant indisponível quando a leitura requer a coleção).

### 7.4 POST /api/bibliotecaria/reindexar

**Descrição.** Reindexa o acervo inteiro a partir do disco.

**Content-Type da requisição:** `application/json`.

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| limpar_colecao | booleano | Não | Se `true`, limpa e recria a coleção antes de reindexar. Default: `false` (upsert idempotente). |

**Resposta 200 (application/json):**

```json
{
  "colecao": "bibliotecaria_obras",
  "obras_encontradas_no_disco": 5,
  "obras_processadas": 5,
  "chunks_indexados": 68,
  "pontos_na_colecao": 68,
  "erros": []
}
```

**Erros:** 503 (Qdrant indisponível).

### 7.5 Tabela de códigos de erro

| Código | Situação |
|--------|----------|
| 400 | PDF inválido, corrompido ou não é um PDF; corpo multipart malformado. |
| 422 | Metadados incompletos (`autor` ou `obra` ausentes/vazios) em `/catalogar`; slug inválido. |
| 502 | Falha externa: NVIDIA NIM, BrasilAPI, Google Books, Open Library ou ISNI SRU indisponíveis. |
| 503 | Qdrant indisponível (indexação, busca ou listagem que requer a coleção). |

---

## 8. Matriz de Testes TDD

| ID | Caso de uso | Cenário | Entrada | Entrada esperada (mock/stub) | Saída esperada | Critério de aceitação | Tipo |
|----|-------------|---------|---------|------------------------------|----------------|-----------------------|------|
| TDD-BIB-01 | AnalisarObraPrevia | Detecção de ISBN por regex quando não informado | PDF com ISBN na primeira página; `isbn` ausente | stub `IPdfExtractor` retorna texto contendo ISBN e `isbns_detectados = ["9788535916247"]` | Rascunho com `isbn` preenchido, fonte `detecao_regex`, status `preenchido` | Regex identifica ISBN-13 corretamente a partir do texto extraído | Unitário de serviço |
| TDD-BIB-02 | AnalisarObraPrevia | Cascata: BrasilAPI responde primeiro (vence) | ISBN informado | stub BrasilAPI → 200 com dados válidos; Google Books e OpenLibrary **não chamados** | `fonte_vencedora = brasilapi`; campos `autor`/`obra`/`ano` preenchidos com dados da BrasilAPI | Apenas BrasilAPI consultada; seus campos preenchem o rascunho | Serviço (mocks HTTP) |
| TDD-BIB-03 | AnalisarObraPrevia | Cascata: BrasilAPI falha, Google Books responde | ISBN | BrasilAPI stub → erro de rede/timeout; Google Books stub → 200 válido; OpenLibrary não chamado | Dados do Google Books preenchidos; `fonte_vencedora = googlebooks` | Cascata prossegue para o próximo provedor somente se o anterior falhar | Serviço (mocks HTTP) |
| TDD-BIB-04 | AnalisarObraPrevia | Cascata: BrasilAPI, Google Books e Open Library falham → 502 | ISBN | todos os stubs HTTP → exceção de rede | Exceção de domínio → HTTP 502; nenhum campo preenchido por fonte externa | Erro 502 quando todas as fontes externas falham | Serviço / contrato |
| TDD-BIB-05 | AnalisarObraPrevia | Consulta ISNI SRU retorna nascimento/morte do autor | `isni` informado | stub ISNI SRU → `nascimento = 1930`, `morte = 2010` | `isni_datas = { nascimento: 1930, morte: 2010 }`; fonte `isni_sru` | Datas do autor preenchidas com fonte ISNI SRU | Serviço |
| TDD-BIB-06 | AnalisarObraPrevia | Sugestão de campos faltantes via NVIDIA_CATALOG_MODEL apenas quando faltam | Rascunho com `autor`/`obra` preenchidos; `area_conhecimento`/`tema` vazios | stub NIM → sugestões para `area_conhecimento`, `tema`, `posicao`, `resumo` | `sugestoes_catalogador` contém apenas os campos faltantes/incertos; campos preenchidos não recebem sugestão | Modelo consultado somente para campos faltantes/vazios/incertos | Serviço (mock NIM) |
| TDD-BIB-07 | AnalisarObraPrevia | Rascunho destaca campos vazios/incertos | Rascunho misto (preenchidos, vazios, incertos) | — | Listas `campos_preenchidos`, `campos_vazios`, `campos_incertos` corretas; `confianca` por campo | Separação exata dos três conjuntos; flags de confiança presentes | Unitário de domínio |
| TDD-BIB-08 | CatalogarObraNoRag | Salvamento de PDF + metadados.json em `./dados/fontes/<slug>/<slug>/` | `autor = "Machado de Assis"`, `obra = "Dom Casmurro"`, metadados completos | stub `IArquivoPort` | Arquivos criados em `./dados/fontes/machado-de-assis/dom-casmurro/` (PDF + `metadados.json`); slugs determinísticos | Diretório e nomes de arquivos seguem o contrato de slugs | Serviço / adaptador FS |
| TDD-BIB-09 | CatalogarObraNoRag | Metadados incompletos (autor ou obra ausente) → 422 | metadados sem `autor` | — | HTTP 422; nada gravado em disco | Validação obrigatória antes de qualquer gravação | Contrato / serviço |
| TDD-BIB-10 | CatalogarObraNoRag | Chunking: texto menor que 1000 | texto de 500 caracteres | — | Exatamente 1 chunk, `posicao = 1`, texto completo | 1 chunk quando texto < 1000 | Unitário de domínio |
| TDD-BIB-11 | CatalogarObraNoRag | Chunking: texto exatamente 1000 | texto de 1000 caracteres | — | Exatamente 1 chunk, `posicao = 1` | 1 chunk quando texto == 1000 | Unitário de domínio |
| TDD-BIB-12 | CatalogarObraNoRag | Chunking: texto maior que 1000 com overlap 150 | texto de 2500 caracteres | — | >= 2 chunks; `posicao` 1..N sem lacunas; os últimos 150 caracteres do chunk N são iguais aos primeiros 150 do chunk N+1; texto completo coberto; último chunk <= 1000 chars | Sobreposição de exatamente 150 caracteres entre chunks consecutivos; 100% do texto coberto | Unitário de domínio |
| TDD-BIB-13 | CatalogarObraNoRag | Geração de embedding 1024 dims | texto de um chunk | stub `IEmbeddingModel` → vetor de 1024 floats | Vetor com exatamente 1024 dimensões | `len(vetor) == 1024` | Adaptador / serviço |
| TDD-BIB-14 | CatalogarObraNoRag | Upsert no Qdrant com payload completo | chunks com vetor + payload | stub `IQdrantPort` | Pontos upserted com `id = chunk_id`, vetor 1024, payload `{obra_id, autor, obra, ano, isbn, isni, area_conhecimento, tema, posicao, regiao, resumo, texto}` | Payload completo presente em todos os pontos | Adaptador / integração |
| TDD-BIB-15 | CatalogarObraNoRag | Índices MatchText em `autor`, `obra`, `area_conhecimento`, `tema` | Coleção com índices criados | stub `IQdrantPort` com índice MatchText ativo | Busca por `"Machado"` retorna a obra de Machado de Assis; busca por tema retorna obras do tema, com payload completo | MatchText funcional nos 4 campos; retorno com payload completo | Integração (Qdrant real ou stub de índice) |
| TDD-BIB-16 | ReindexarAcervo | Reindexar acervo inteiro a partir do disco; idempotente (sem duplicar pontos) | `./dados/fontes` com 2 obras; coleção já populada | stub FS com 2 obras; stub Qdrant com contador de pontos | `pontos_na_colecao == total de chunks do disco`; nenhum `chunk_id` duplicado | Execução repetida não duplica pontos (upsert idempotente por `chunk_id`) | Integração |
| TDD-BIB-17 | ReindexarAcervo | Reindexação com limpeza de coleção | `limpar_colecao = true` | — | Coleção recriada vazia e repopulada; estatísticas condizem com o disco | Coleção limpa e reindexada totalmente | Integração |
| TDD-BIB-18 | AnalisarObraPrevia | PDF corrompido → 400 | Arquivo não-PDF / corrompido | stub `IPdfExtractor.validar_pdf` → `valido = false` | HTTP 400; nenhum rascunho retornado; nenhuma chamada externa | Erro 400 antes de qualquer chamada externa | Contrato / serviço |
| TDD-BIB-19 | CatalogarObraNoRag | Qdrant down → 503; gravação em disco já feita | Metadados válidos | stub `IQdrantPort.upsert_pontos` → exceção de conexão | HTTP 503; PDF + `metadados.json` já gravados em disco; `status_catalogacao = erro` | Erro 503 apenas na indexação; persistência em disco já realizada | Contrato / serviço |
| TDD-BIB-20 | AnalisarObraPrevia | NIM down na sugestão de campos faltantes → 502 | Rascunho com campos faltantes | stub `ICatalogoModel` → exceção | HTTP 502 | Falha do NIM na Etapa 1 propaga como 502 | Contrato / serviço |
| TDD-BIB-21 | AnalisarObraPrevia | ISBN não encontrado em nenhuma fonte externa | ISBN inexistente | cascata: todos os stubs retornam `nao_encontrado` | `isbn` preenchido (detectado por regex); `autor`/`obra` vazios; `campos_incertos` inclui `autor` e `obra` | ISBN detectado por regex persiste mesmo sem fonte externa | Serviço |
| TDD-BIB-22 | CatalogarObraNoRag | Transição de status `rascunho` → `indexado` | Obra catalogada com sucesso | — | `status_catalogacao == indexado` após upsert bem-sucedido | Transição de estado conforme invariante R-OB-07 | Unitário de domínio |

---

## 9. Critérios de aceitação do contexto (Definition of Done)

- [ ] Toda a matriz TDD (TDD-BIB-01 a TDD-BIB-22) passa.
- [ ] Coleção `bibliotecaria_obras` criada com vetores de 1024 dimensões e payload completo de cada chunk.
- [ ] Índices `MatchText` funcionais em `autor`, `obra`, `area_conhecimento` e `tema`; busca por texto retorna a obra correta.
- [ ] Reindexação idempotente: execução repetida não duplica pontos no Qdrant.
- [ ] Endpoints retornam exatamente os contratos JSON e códigos de erro (400 / 422 / 502 / 503) especificados na Seção 7.
- [ ] Etapa 1 nunca grava PDF nem `metadados.json` em disco e nunca insere pontos no Qdrant.
- [ ] Etapa 2 grava PDF e `metadados.json` em disco antes de qualquer indexação.
- [ ] Modelos fixos da BibliotecarIA em uso: `NVIDIA_EMBED_MODEL=baai/bge-m3` e `NVIDIA_CATALOG_MODEL=meta/llama-3.1-8b-instruct`; nunca `NVIDIA_WRITER_OPTIONS`.

---

## 10. Rastreabilidade com Spec 00

| Elemento desta spec | Correspondente em `specs/00_arquitetura_e_ddd.md` |
|---------------------|---------------------------------------------------|
| `POST /api/bibliotecaria/analisar-pdf` | Seção 2.1, Etapa 1 |
| `POST /api/bibliotecaria/catalogar` | Seção 2.1, Etapa 2 |
| `POST /api/bibliotecaria/reindexar` | Seção 2.1, reindexação do acervo |
| `GET /api/bibliotecaria/obras` | Listagem de obras (extensão consistente) |
| Entidade `Obra` | Seção 2.1 (agregado raiz) |
| Entidade `Chunk` | Seção 2.1 (entidade com vetor 1024 + payload) |
| `MetadadosCatalogo` | Seção 2.1 (`AnalisePDF` DTO transient) — detalhado aqui |
| `IPdfExtractor` | `IPortoExtraicaoPDF` + `IPortoDetectaISBN` |
| `IClienteBibliotecaExterna` | `IPortoConsultaCatalogoExterno` + `IPortoConsultaISNI` |
| `ICatalogoModel` | `IPortoSugerirCamposFaltantes` |
| `IEmbeddingModel` | `IPortoGeradorEmbedding` |
| `IQdrantPort` | `IPortoVectorStore` |
| `IArquivoPort` | `IPortoRepositorioObras` |
| Coleção `bibliotecaria_obras`, 1024 dims, índices `MatchText` | Seções 2.1, 5, 6 |
| Chunking `size=1000`, `overlap=150` | `.env` (`CHUNK_SIZE=1000`, `CHUNK_OVERLAP=150`) e Seção 2.1 |

---

Fim da especificação. Este documento é auto-contido e inequívoco; não contém código de aplicação.
