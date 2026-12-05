# Spec 02 — Bounded Context Roteirizacao

**Projeto:** autorIA
**Contexto:** Roteirizacao — Planejamento granular do livro pelo autor humano (roteiros, capítulos e unidades de escrita)
**Versão:** 1.0
**Status:** Especificação de domínio e contratos (sem implementação)
**Idioma:** Português do Brasil
**Arquivo:** `specs/02_spec_roteirizacao.md`
**Consistência:** mantém os nomes de endpoints, entidades, portas e pastas de disco definidos em `specs/00_arquitetura_e_ddd.md` e `specs/01_spec_bibliotecaria.md`

---

## 0. Resumo executivo

O bounded context `Roteirizacao` é responsável pela estruturação do roteiro de escrita: leitura e escrita de capítulos (`meta.yaml`) e unidades granulares (um arquivo `.md` por parágrafo com frontmatter YAML obrigatório). Não gera texto de unidades — somente organiza, serializa e valida a estrutura fonte consumida pelo contexto `EstudioEscrita`.

A persistência é 100% em filesystem, sem banco relacional:

- `./dados/roteiros/<roteiro_id>/` — diretório do livro/roteiro (`roteiro_id` = slug do diretório).
- `./dados/roteiros/<roteiro_id>/<capitulo_id>/meta.yaml` — metadados do capítulo.
- `./dados/roteiros/<roteiro_id>/<capitulo_id>/<unidade_id>.md` — unidade com frontmatter YAML + corpo markdown.
- `./dados/roteiros/<roteiro_id>/<capitulo_id>/<unidade_id>.gerado.md` — versão aprovada/revisada da unidade, persistida incrementalmente.

Todos os provedores de IA são 100% NVIDIA NIM via OpenAI SDK; este contexto não chama modelos de IA — apenas expõe e valida a estrutura que o `EstudioEscrita` consumirá.

---

## 1. Escopo e limites do contexto

**Inclui:**

- Criação, listagem e leitura de livros/roteiros a partir de uma obra já catalogada no contexto `Bibliotecaria` (referência a `slug_autor` e `slug_obra` de `./dados/fontes/<slug-autor>/<slug-obra>/`).
- Criação de capítulos com `meta.yaml`.
- Criação, leitura, atualização e exclusão de unidades granulares (arquivo `.md` com frontmatter YAML + corpo).
- Leitura e gravação de textos gerados (`.gerado.md`) — versão aprovada/revisada da unidade.
- Parser/serializador YAML+Markdown do frontmatter da unidade.
- Fluxo "continuar o livro de onde parou": identificar a próxima unidade pendente (sem `.gerado.md`).

**Não inclui:**

- Geração de texto de unidades (pertence ao `EstudioEscrita`).
- Busca semântica/RAG no Qdrant (pertence ao `EstudioEscrita`, via `rag_query` da unidade).
- Qualquer banco relacional, ORM ou migration.
- Uso de modelos de `NVIDIA_WRITER_OPTIONS` (exclusivo do EstudioEscrita).

---

## 2. Glossário / linguagem ubíqua

| Termo | Significado |
|-------|-------------|
| LivroRoteiro | Agregado raiz. Representa o plano de escrita de uma obra, identificado por `roteiro_id` (slug do diretório em `./dados/roteiros/`). Contém capítulos. |
| Capitulo | Entidade filha de `LivroRoteiro`. Pasta dentro de um roteiro; possui `meta.yaml` e unidades. Identificado por `capitulo_id`. |
| Unidade | Entidade filha de `Capitulo`. Um parágrafo de escrita; arquivo `<unidade_id>.md` com frontmatter YAML obrigatório, seção `# Instrução` e corpo markdown. |
| Frontmatter | Bloco YAML delimitado por `---` no topo do arquivo `.md`, com os campos obrigatórios da unidade (tabela da Seção 3.3). |
| Texto gerado (`.gerado.md`) | Versão aprovada/revisada da unidade, persistida incrementalmente em disco. |
| Slug | Identificador de caminho: `[a-z0-9]+(-[a-z0-9]+)*`, sem espaços nem acentos. |
| Unidade pendente | Unidade que ainda não possui arquivo `.gerado.md` (ainda não escrita/revisada). |
| Unidade corrente | Última unidade com `.gerado.md` no disco; ponto de retomada da escrita. |

---

## 3. Modelo de domínio

Todas as entidades abaixo são de domínio (pureza de regras de negócio), sem dependência de frameworks ou persistência. Atributos listados com tipo semântico; a escolha de tipo físico cabe à camada de aplicação.

### 3.1 LivroRoteiro (agregado raiz)

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| id | identificador (slug) | Sim | `roteiro_id`; slug do diretório em `./dados/roteiros/<roteiro_id>/`. Imutável após criação. |
| slug_autor | slug | Sim | Autor da obra-base; referencia diretório `./dados/fontes/<slug-autor>/...`. |
| slug_obra | slug | Sim | Obra-base; referencia diretório `./dados/fontes/<slug-autor>/<slug-obra>/`. |
| titulo | texto (1..200) | Sim | Título do roteiro/plano de escrita. Não vazio. |
| status | enum | Sim | `rascunho` \| `em_escrita` \| `pausado` \| `concluido`. Inicial: `rascunho`. |
| capitulos | lista de Capitulo | Sim | Capítulos do roteiro, ordenados por `numero`. |
| atualizado_em | timestamp | Sim | Instante da última alteração no roteiro, capítulos ou unidades. |

**Regras de domínio do LivroRoteiro:**

- **R-ROTE-01.** `id` é um slug válido (`[a-z0-9]+(-[a-z0-9]+)*`) e identifica unicamente o diretório do roteiro em `./dados/roteiros/`.
- **R-ROTE-02.** `(slug_autor, slug_obra)` deve referenciar uma obra existente no catálogo da `Bibliotecaria` (`./dados/fontes/<slug-autor>/<slug-obra>/metadados.json` existe). A validação de existência cabe ao caso de uso/serviço de aplicação.
- **R-ROTE-03.** Um novo roteiro nasce com `status == rascunho` e `capitulos` vazio.
- **R-ROTE-04.** `atualizado_em` é atualizado a cada criação ou alteração de capítulo ou unidade do roteiro.
- **R-ROTE-05.** Transições de status: `rascunho` → `em_escrita` (primeira unidade passa a ser escrita); `em_escrita` ↔ `pausado` (autor pausa/retoma); `em_escrita` → `concluido` (todas as unidades possuem `.gerado.md`).

### 3.2 Capitulo

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| id | identificador (slug) | Sim | `capitulo_id`; slug do diretório do capítulo: `./dados/roteiros/<roteiro_id>/<capitulo_id>/`. Imutável após criação. |
| numero | inteiro >= 1 | Sim | Número ordinal do capítulo dentro do roteiro (1-based, sem lacunas). |
| titulo | texto (1..200) | Sim | Título do capítulo. Não vazio. |
| meta_yaml_path | caminho | Sim | Caminho do arquivo `meta.yaml` no disco: `./dados/roteiros/<roteiro_id>/<capitulo_id>/meta.yaml`. |
| unidades | lista de Unidade | Sim | Unidades do capítulo, ordenadas por ordem de criação/posição. |
| status | enum | Sim | `rascunho` \| `em_escrita` \| `concluido`. |
| resumo_gerado | texto | Não | Resumo opcional do capítulo produzido/revisado (texto gerado do capítulo). |

**Regras de domínio do Capitulo:**

- **R-CAP-01.** `numero` começa em 1 e incrementa de 1 em 1 sem lacunas dentro de um mesmo roteiro.
- **R-CAP-02.** O diretório do capítulo é criado no disco com `meta.yaml` no momento da criação do capítulo.
- **R-CAP-03.** Um capítulo só pode ser marcado `concluido` quando todas as suas unidades possuem `.gerado.md`.

### 3.3 Unidade (arquivo `.md` com frontmatter YAML)

Campos do frontmatter YAML (todos obrigatórios):

| Campo | Tipo | Obrigatório | Descrição e invariantes |
|-------|------|-------------|-------------------------|
| id | string | Sim | Identificador da unidade; único dentro de todo o livro (não apenas dentro do capítulo). |
| tese | string não vazia | Sim | Ideia central/tes da unidade (o que o parágrafo deve afirmar). |
| rag_query | string não vazia | Sim | Consulta usada para recuperar trechos da BibliotecarIA (Qdrant). |
| temas_busca | string[] | Sim | Lista de temas para busca; pode ser vazia, mas o campo deve existir. |
| fontes_prioritarias | lista de {autor, obra_contem} | Sim | Fontes prioritárias; cada item tem `autor` (string não vazia) e `obra_contem` (string não vazia). A lista pode ser vazia. |
| evidencias_obrigatorias | string[] | Sim | Evidências que o texto gerado deve cobrir. Pode ser vazia. |
| desenvolvimentos_obrigatorios | string[] | Sim | Desenvolvimentos que o texto deve conter. Pode ser vazia. |
| escopo_excluido | string[] | Sim | Conteúdo explicitamente excluído da unidade. Pode ser vazia. |
| tamanho_esperado | inteiro > 0 | Sim | Número alvo de palavras (ou caracteres, conforme convenção adotada) da unidade. |

Após o frontmatter, o arquivo deve conter:

- Seção `# Instrução` (texto da instrução de escrita para aquela unidade, não vazio).
- Corpo markdown (inicialmente vazio ou com rascunho do autor).

**Regras de domínio da Unidade:**

- **R-UNI-01.** `id` é único dentro de todo o livro. `id` duplicado → erro de domínio (mapeado a HTTP 409).
- **R-UNI-02.** Todos os campos do frontmatter da tabela acima são obrigatórios; ausência de qualquer um → erro de domínio (mapeado a HTTP 422).
- **R-UNI-03.** `tamanho_esperado` deve ser inteiro estritamente positivo.
- **R-UNI-04.** Cada item de `fontes_prioritarias` deve ter `autor` e `obra_contem` não vazios.
- **R-UNI-05.** O corpo markdown fica inicialmente vazio (ou com rascunho do autor); o texto definitivo aprovado vive em `.gerado.md`.

### 3.4 Texto gerado (`.gerado.md`)

| Atributo | Tipo semântico | Obrigatório | Descrição e invariantes |
|----------|----------------|-------------|-------------------------|
| unidade_id | identificador | Sim | Identifica a unidade a que o texto gerado pertence. |
| caminho | caminho | Sim | `./dados/roteiros/<roteiro_id>/<capitulo_id>/<unidade_id>.gerado.md`. |
| conteudo | texto | Sim | Texto aprovado/revisado da unidade. Persistido incrementalmente (cada gravação substitui a versão anterior por inteiro). |
| versao | inteiro >= 1 | Não | Número da versão do texto gerado; incrementa a cada gravação de aceite/revisão. |

**Regras de domínio do Texto Gerado:**

- **R-GER-01.** Um `.gerado.md` só existe se a unidade correspondente `.md` existir.
- **R-GER-02.** A leitura de uma unidade retorna: frontmatter, `# Instrução`, corpo do `.md` e, se existir, o conteúdo do `.gerado.md` como versão corrente aprovada.
- **R-GER-03.** Uma unidade sem `.gerado.md` é considerada pendente (ainda não escrita/revisada).

---

## 4. Formato do arquivo .md e Serialização YAML/Markdown

### 4.1 Formato do arquivo de unidade

Um arquivo de unidade `<unidade_id>.md` segue estritamente esta ordem:

```
---
id: <string>
tese: <string>
rag_query: <string>
temas_busca:
  - <string>
fontes_prioritarias:
  - autor: <string>
    obra_contem: <string>
evidencias_obrigatorias:
  - <string>
desenvolvimentos_obrigatorios:
  - <string>
escopo_excluido:
  - <string>
tamanho_esperado: <inteiro>
---
# Instrução
<texto da instrução de escrita para esta unidade>

<corpo markdown da unidade (inicialmente vazio ou rascunho do autor)>
```

Regras:

- O frontmatter deve estar no **topo do arquivo**, delimitado por `---` na primeira e última linha do bloco.
- Nada pode preceder o primeiro `---` (sem BOM, espaços ou comentários antes dele).
- Após o segundo `---`, a próxima linha não vazia deve ser `# Instrução` seguida do texto da instrução.
- Após a instrução, vem o corpo markdown da unidade (pode iniciar vazio).
- A seção `# Instrução` é obrigatória, mesmo que o corpo esteja vazio.

### 4.2 Regras de parse (deserialização)

Ao ler um arquivo de unidade:

1. Verificar que o arquivo começa com `---` na primeira linha.
2. Ler linhas até o fechamento `---` → bloco YAML do frontmatter.
3. Fazer parse do YAML em dicionário/mapa.
4. Validar presença de todos os campos obrigatórios (tabela da Seção 3.3). Campo obrigatório ausente, ou `tamanho_esperado` não inteiro positivo → erro de domínio (HTTP 422).
5. Separar o restante do arquivo após o segundo `---`:
   - Extrair a seção `# Instrução` e seu texto.
   - O restante é o corpo markdown da unidade.
6. Se o arquivo não tiver segundo `---` ou não tiver seção `# Instrução` → erro de domínio (HTTP 422, estrutura inválida).
7. Comentários YAML dentro do frontmatter, quando presentes, devem ser preservados na serialização sempre que possível (não é requisito de validação).

### 4.3 Regras de serialização

Ao escrever um arquivo de unidade:

1. Escrever `---` na primeira linha.
2. Escrever o frontmatter YAML com os campos na ordem fixa: `id`, `tese`, `rag_query`, `temas_busca`, `fontes_prioritarias`, `evidencias_obrigatorias`, `desenvolvimentos_obrigatorios`, `escopo_excluido`, `tamanho_esperado`.
3. Escrever `---` de fechamento.
4. Escrever `# Instrução` seguido do texto da instrução.
5. Escrever o corpo markdown da unidade.
6. Preservar a ordem dos campos e, quando possível, comentários do YAML original.
7. `tamanho_esperado` serializado como inteiro; listas serializadas de forma que a releitura reproduza os mesmos valores.

### 4.4 Unidade sem vs. com `.gerado.md`

| Situação | Arquivo no disco | Conteúdo retornado pela leitura da unidade |
|----------|------------------|--------------------------------------------|
| Unidade nunca escrita | `<unidade_id>.md` apenas | frontmatter + `# Instrução` + corpo (vazio ou rascunho); `gerado_disponivel = false`; `conteudo_gerado = null` |
| Unidade escrita/revisada | `<unidade_id>.md` + `<unidade_id>.gerado.md` | frontmatter + `# Instrução` + corpo + `gerado_disponivel = true`; `conteudo_gerado` = conteúdo do `.gerado.md` (versão corrente aprovada) |

### 4.5 Continuidade — continuar o livro de onde parou

Fluxo de retomada:

1. Listar todos os capítulos do roteiro em ordem de `numero`.
2. Dentro de cada capítulo, listar as unidades em ordem de criação/posição.
3. Percorrer unidades ordenadas; a **primeira unidade que não possui `.gerado.md`** é a próxima unidade pendente (ponto de retomada).
4. Se todas as unidades de todos os capítulos possuem `.gerado.md` → não há unidade pendente (livro concluído ou aguardando novo capítulo/unidade).
5. Retornar a unidade pendente encontrada (frontmatter, instrução, corpo vazio) para o autor iniciar a escrita dela.

---

## 5. Portas e Adaptadores (resumo)

Conforme `specs/00_arquitetura_e_ddd.md` Seção 2.2, as portas do contexto `Roteirizacao` são:

| Porta | Operações | Mapeamento spec 00 |
|-------|-----------|--------------------|
| `IRoteiroRepositorio` | salvar/ler capítulo, salvar/ler unidade, listar unidades, ler `.gerado.md`, salvar `.gerado.md`, excluir unidade | `IPortoLeitorRoteiro` + `IPortoEscritorRoteiro` + leitura/escrita de unidades geradas |
| `ISerializadorUnidadeYamlMd` | parse (ler frontmatter + instrução + corpo) e serialize (escrever frontmatter + instrução + corpo) | `IPortoSerializadorFrontmatter` |
| `IValidadorEstruturaUnidade` | validar campos obrigatórios do frontmatter e consistência da estrutura do `.md` | `IPortoValidadorEstruturaUnidade` |

**Adaptador candidato:**

- `RoteiroArquivoAdapter`: implementa `IRoteiroRepositorio` sobre `./dados/roteiros/<roteiro_id>/<capitulo_id>/` (`meta.yaml`, `.md`, `.gerado.md`). Tecnologia de exemplo: I/O de filesystem nativo de Python. Não gera texto de IA.

**Organização de disco adotada pelo adaptador:**

```
./dados/roteiros/<roteiro_id>/                         # diretório do livro/roteiro
└── <capitulo_id>/
    ├── meta.yaml                                      # {id, numero, titulo, unidades: [{id, arquivo}]}
    ├── <unidade_id>.md                                # frontmatter YAML + # Instrução + corpo
    └── <unidade_id>.gerado.md                         # texto aprovado/revisado (opcional)
```

**Contrato semântico do `meta.yaml` do capítulo:**

```yaml
id: <capitulo_id>
numero: <inteiro>
titulo: <string>
unidades:
  - id: <unidade_id>
    arquivo: <unidade_id>.md
```

**Observação de consistência com outras specs:** este contexto não acessa Qdrant nem NVIDIA NIM. A busca de trechos (`rag_query`) é consumida pelo `EstudioEscrita`. Este contexto apenas valida e armazena a estrutura.

---

## 6. Contratos da API CRUD

Todos os endpoints vivem sob `http://127.0.0.1:8000` (backend vinculado apenas a loopback, conforme `specs/00_arquitetura_e_ddd.md`). Base path: `/api/roteiros`.

### 6.1 POST /api/roteiros

**Descrição.** Cria um livro/roteiro a partir de uma obra já catalogada no contexto `Bibliotecaria`.

**Content-Type da requisição:** `application/json`.

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| id | slug | Sim | `roteiro_id`; slug do diretório em `./dados/roteiros/`. |
| slug_autor | slug | Sim | Autor da obra-base (deve existir em `./dados/fontes/<slug-autor>/`). |
| slug_obra | slug | Sim | Obra-base (deve existir em `./dados/fontes/<slug-autor>/<slug-obra>/`). |
| titulo | texto (1..200) | Sim | Título do roteiro. |

**Resposta 201 (application/json):** objeto `livro_roteiro`:

```json
{
  "id": "plano-dom-casmurro",
  "slug_autor": "machado-de-assis",
  "slug_obra": "dom-casmurro",
  "titulo": "Plano de escrita — Dom Casmurro",
  "status": "rascunho",
  "capitulos": [],
  "atualizado_em": "2026-12-05T15:03:00Z"
}
```

**Erros:** 409 (roteiro com `id` já existente); 422 (campos obrigatórios ausentes/inválidos, slug inválido); 404 (obra-base não encontrada no catálogo da `Bibliotecaria`, quando a validação cruzada for exigida); 400 (corpo malformado).

### 6.2 GET /api/roteiros

**Descrição.** Lista todos os roteiros existentes (leitura primária do filesystem `./dados/roteiros/`).

**Resposta 200 (application/json):**

```json
{
  "roteiros": [
    {
      "id": "plano-dom-casmurro",
      "slug_autor": "machado-de-assis",
      "slug_obra": "dom-casmurro",
      "titulo": "Plano de escrita — Dom Casmurro",
      "status": "rascunho",
      "capitulos": 3,
      "unidades": 12,
      "unidades_pendentes": 4,
      "atualizado_em": "2026-12-05T15:03:00Z"
    }
  ],
  "total": 1
}
```

**Erros:** 503 (falha de leitura do filesystem).

### 6.3 GET /api/roteiros/{roteiro_id}

**Descrição.** Detalhe de um roteiro com capítulos e unidades (metadados; não o conteúdo completo do corpo de cada unidade).

**Parâmetros de caminho:** `roteiro_id` (slug).

**Resposta 200 (application/json):**

```json
{
  "id": "plano-dom-casmurro",
  "slug_autor": "machado-de-assis",
  "slug_obra": "dom-casmurro",
  "titulo": "Plano de escrita — Dom Casmurro",
  "status": "em_escrita",
  "capitulos": [
    {
      "id": "capitulo-1",
      "numero": 1,
      "titulo": "Capítulo 1 — O encontro",
      "meta_yaml_path": "./dados/roteiros/plano-dom-casmurro/capitulo-1/meta.yaml",
      "status": "em_escrita",
      "unidades": [
        { "id": "unidade-1-1", "numero_ordem": 1, "tese": "...", "gerado_disponivel": false },
        { "id": "unidade-1-2", "numero_ordem": 2, "tese": "...", "gerado_disponivel": true }
      ],
      "atualizado_em": "2026-12-05T15:03:00Z"
    }
  ],
  "atualizado_em": "2026-12-05T15:03:00Z"
}
```

**Erros:** 404 (roteiro não encontrado).

### 6.4 POST /api/roteiros/{roteiro_id}/capitulos

**Descrição.** Cria um capítulo dentro de um roteiro (gera `meta.yaml` no disco).

**Content-Type da requisição:** `application/json`.

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| id | slug | Sim | `capitulo_id`; slug do diretório do capítulo. |
| numero | inteiro >= 1 | Sim | Número ordinal do capítulo. |
| titulo | texto (1..200) | Sim | Título do capítulo. |

**Resposta 201 (application/json):**

```json
{
  "id": "capitulo-1",
  "numero": 1,
  "titulo": "Capítulo 1 — O encontro",
  "meta_yaml_path": "./dados/roteiros/plano-dom-casmurro/capitulo-1/meta.yaml",
  "status": "rascunho",
  "unidades": [],
  "roteiro_id": "plano-dom-casmurro"
}
```

**Erros:** 404 (roteiro não encontrado); 409 (capítulo com `id` já existente ou `numero` já usado no roteiro); 422 (campos obrigatórios ausentes/inválidos).

### 6.5 GET /api/roteiros/{roteiro_id}/capitulos/{capitulo_id}

**Descrição.** Capítulo com suas unidades (metadados das unidades, sem conteúdo completo do corpo).

**Parâmetros de caminho:** `roteiro_id`, `capitulo_id`.

**Resposta 200 (application/json):** objeto de capítulo conforme 6.3, incluindo lista de unidades com `id`, `tese`, `gerado_disponivel`, `tamanho_esperado`.

**Erros:** 404 (roteiro ou capítulo não encontrado).

### 6.6 POST /api/roteiros/{roteiro_id}/capitulos/{capitulo_id}/unidades

**Descrição.** Cria uma unidade (grava `<unidade_id>.md` com frontmatter YAML válido + `# Instrução` + corpo inicial vazio/rascunho).

**Content-Type da requisição:** `application/json`.

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| id | string | Sim | `unidade_id`; único no livro. |
| tese | string | Sim | (tabela 3.3) |
| rag_query | string | Sim | (tabela 3.3) |
| temas_busca | string[] | Sim | (tabela 3.3) |
| fontes_prioritarias | lista de {autor, obra_contem} | Sim | (tabela 3.3) |
| evidencias_obrigatorias | string[] | Sim | (tabela 3.3) |
| desenvolvimentos_obrigatorios | string[] | Sim | (tabela 3.3) |
| escopo_excluido | string[] | Sim | (tabela 3.3) |
| tamanho_esperado | inteiro > 0 | Sim | (tabela 3.3) |
| instrucao | string não vazia | Sim | Texto da seção `# Instrução`. |
| corpo | string | Não | Corpo markdown inicial (default: vazio). |

**Resposta 201 (application/json):**

```json
{
  "roteiro_id": "plano-dom-casmurro",
  "capitulo_id": "capitulo-1",
  "unidade": {
    "id": "unidade-1-3",
    "tese": "...",
    "arquivo": "./dados/roteiros/plano-dom-casmurro/capitulo-1/unidade-1-3.md",
    "gerado_disponivel": false,
    "criado_em": "2026-12-05T15:03:00Z"
  }
}
```

**Erros:** 404 (roteiro ou capítulo não encontrado); 409 (`unidade.id` já existente no livro); 422 (frontmatter inválido: campo obrigatório ausente, `tamanho_esperado` não positivo, `instrucao` vazia, `fontes_prioritarias` com `autor`/`obra_contem` vazios).

### 6.7 GET /api/roteiros/{roteiro_id}/unidades/{unidade_id}

**Descrição.** Conteúdo completo da unidade: frontmatter, `# Instrução`, corpo e `.gerado.md` se existir.

**Parâmetros de caminho:** `roteiro_id`, `unidade_id`.

**Resposta 200 (application/json):**

```json
{
  "roteiro_id": "plano-dom-casmurro",
  "capitulo_id": "capitulo-1",
  "unidade_id": "unidade-1-3",
  "frontmatter": {
    "id": "unidade-1-3",
    "tese": "...",
    "rag_query": "...",
    "temas_busca": [...],
    "fontes_prioritarias": [...],
    "evidencias_obrigatorias": [...],
    "desenvolvimentos_obrigatorios": [...],
    "escopo_excluido": [...],
    "tamanho_esperado": 300
  },
  "instrucao": "Escreva o parágrafo ...",
  "corpo": "...",
  "gerado_disponivel": true,
  "conteudo_gerado": "...versão aprovada/revisada...",
  "versao_gerado": 1,
  "caminho_arquivo": "./dados/roteiros/plano-dom-casmurro/capitulo-1/unidade-1-3.md",
  "caminho_gerado": "./dados/roteiros/plano-dom-casmurro/capitulo-1/unidade-1-3.gerado.md"
}
```

Se não houver `.gerado.md`: `gerado_disponivel = false`, `conteudo_gerado = null`, `versao_gerado = null`.

**Erros:** 404 (roteiro ou unidade não encontrado).

### 6.8 PUT /api/roteiros/{roteiro_id}/unidades/{unidade_id}

**Descrição.** Atualiza frontmatter e/ou corpo de uma unidade existente. Não altera o `.gerado.md` (texto aprovado só muda pelo `EstudioEscrita`).

**Content-Type da requisição:** `application/json`.

**Corpo da requisição:** campos opcionais do frontmatter e/ou `instrucao` e/ou `corpo`. Pelo menos um campo deve ser informado.

**Resposta 200 (application/json):**

```json
{
  "roteiro_id": "plano-dom-casmurro",
  "capitulo_id": "capitulo-1",
  "unidade_id": "unidade-1-3",
  "atualizado_em": "2026-12-05T15:05:00Z",
  "campos_atualizados": ["tese", "corpo"]
}
```

**Erros:** 404 (unidade não encontrada); 422 (frontmatter inválido nos campos informados); 400 (nenhum campo informado para atualização).

### 6.9 DELETE /api/roteiros/{roteiro_id}/unidades/{unidade_id}

**Descrição.** Exclui uma unidade (remove `<unidade_id>.md` e, se existir, `<unidade_id>.gerado.md` do disco).

**Parâmetros de caminho:** `roteiro_id`, `unidade_id`.

**Resposta 200 (application/json):**

```json
{
  "roteiro_id": "plano-dom-casmurro",
  "unidade_id": "unidade-1-3",
  "excluida": true,
  "arquivos_removidos": ["unidade-1-3.md", "unidade-1-3.gerado.md"]
}
```

**Erros:** 404 (unidade não encontrada).

### 6.10 GET /api/roteiros/{roteiro_id}/proxima-unidade-pendente

**Descrição.** Retorna a próxima unidade sem `.gerado.md` (continuar o livro de onde parou), percorrendo capítulos por `numero` e unidades por ordem de criação.

**Parâmetros de caminho:** `roteiro_id`.

**Resposta 200 (application/json) — unidade pendente encontrada:**

```json
{
  "roteiro_id": "plano-dom-casmurro",
  "capitulo_id": "capitulo-1",
  "unidade": {
    "id": "unidade-1-3",
    "numero_ordem_no_capitulo": 3,
    "tese": "...",
    "rag_query": "...",
    "temas_busca": [...],
    "fontes_prioritarias": [...],
    "evidencias_obrigatorias": [...],
    "desenvolvimentos_obrigatorios": [...],
    "escopo_excluido": [...],
    "tamanho_esperado": 300,
    "instrucao": "...",
    "corpo": "",
    "arquivo": "./dados/roteiros/plano-dom-casmurro/capitulo-1/unidade-1-3.md",
    "gerado_disponivel": false
  }
}
```

**Resposta 200 (application/json) — sem unidade pendente:**

```json
{
  "roteiro_id": "plano-dom-casmurro",
  "unidade_pendente": null,
  "mensagem": "Todas as unidades dos capítulos existentes possuem texto gerado (.gerado.md)."
}
```

**Erros:** 404 (roteiro não encontrado ou roteiro sem capítulos).

### 6.11 Tabela de códigos de erro

| Código | Situação |
|--------|----------|
| 400 | Corpo da requisição malformado; nenhum campo informado para atualização (PUT). |
| 404 | Roteiro, capítulo ou unidade não encontrado; rota sem capítulos para `proxima-unidade-pendente`. |
| 409 | `id` de roteiro, `id`/`numero` de capítulo ou `id` de unidade duplicado no livro. |
| 422 | Frontmatter inválido: campo obrigatório ausente, `tamanho_esperado` não inteiro positivo, `instrucao` vazia, `fontes_prioritarias` com `autor`/`obra_contem` vazios, slug inválido. |
| 503 | Falha de leitura/gravação no filesystem de roteiros. |

---

## 7. Matriz de Testes TDD

| ID | Cenário | Entrada | Mock/stub | Saída esperada | Critério de aceitação | Tipo |
|----|---------|---------|-----------|----------------|-----------------------|------|
| TDD-ROTE-01 | Parse de frontmatter YAML válido com todos os campos | Arquivo `.md` com frontmatter completo (todos os campos da Seção 3.3) + `# Instrução` + corpo | stub `ISerializadorUnidadeYamlMd` lendo arquivo real de teste | Objeto com frontmatter parseado, instrução e corpo separados; todos os campos presentes com tipos corretos (`tamanho_esperado` inteiro; `fontes_prioritarias` lista de objetos) | Todos os 9 campos do frontmatter presentes e tipados corretamente; instrução e corpo separados corretamente | Unitário (parser) |
| TDD-ROTE-02 | Parse de frontmatter com campo obrigatório ausente → 422 | Arquivo `.md` sem `tamanho_esperado` (ou outro campo obrigatório) | stub `ISerializadorUnidadeYamlMd` → lança exceção de domínio "campo obrigatório ausente" | HTTP 422 com identificação do campo ausente; nada gravado/alterado | Erro 422 quando qualquer campo obrigatório do frontmatter falta | Contrato / serviço |
| TDD-ROTE-03 | Serialização preservando frontmatter + instrução + corpo | Objeto domínio da unidade (frontmatter completo, instrução, corpo) | spy `IRoteiroRepositorio` de gravação | Arquivo `.md` no disco com `---` … `---` + `# Instrução` + corpo, na ordem fixa de campos; releitura do arquivo produz o mesmo objeto (round-trip) | Round-trip serialize→parse→serialize é idêntico; ordem dos campos preservada | Unitário (serializador) + integração FS |
| TDD-ROTE-04 | Leitura de unidade sem `.gerado.md` | Unidade `.md` existente, sem `.gerado.md` | stub `IRoteiroRepositorio.ler_unidade` | Resposta com `gerado_disponivel = false`, `conteudo_gerado = null`, corpo do `.md` (vazio ou rascunho) | Unidade sem versão gerada é reportada como pendente | Serviço / contrato |
| TDD-ROTE-05 | Leitura de unidade com `.gerado.md` | Unidade `.md` + `.gerado.md` no disco | stub `IRoteiroRepositorio` retornando conteúdo do `.gerado.md` | Resposta com `gerado_disponivel = true`, `conteudo_gerado` = conteúdo do `.gerado.md`, `versao_gerado` preenchido | A versão aprovada (`.gerado.md`) é retornada junto ao frontmatter | Serviço / contrato |
| TDD-ROTE-06 | "Continuar de onde parou": próxima unidade sem `.gerado.md` | Roteiro com 2 capítulos; algumas unidades com `.gerado.md` | stub `IRoteiroRepositorio.listar_unidades_ordenadas` com flag `gerado_disponivel` | Retorna a **primeira** unidade ordenada (capítulo por `numero`, unidade por ordem) com `gerado_disponivel = false`; se todas tiverem `.gerado.md`, retorna `unidade_pendente = null` | Retorno é a primeira unidade sem `.gerado.md` na ordem de percurso; `null` quando não há pendentes | Serviço / contrato |
| TDD-ROTE-07 | Criação de capítulo gera `meta.yaml` no disco | POST capítulo com `id`, `numero`, `titulo` | stub `IRoteiroRepositorio.salvar_capitulo` | Arquivo `./dados/roteiros/<roteiro>/<capitulo>/meta.yaml` criado com {id, numero, titulo}; resposta 201 com capítulo | `meta.yaml` existe no disco com conteúdo correspondente; capítulo listado no roteiro | Serviço / adaptador FS |
| TDD-ROTE-08 | Criação de unidade grava `.md` com frontmatter válido | POST unidade com todos os campos do frontmatter + `instrucao` | stub `ISerializadorUnidadeYamlMd` + `IRoteiroRepositorio.salvar_unidade` | Arquivo `<unidade_id>.md` criado com frontmatter `---…---` + `# Instrução` + corpo; resposta 201 | Frontmatter do arquivo criado parseia e valida com todos os campos obrigatórios | Serviço / adaptador FS |
| TDD-ROTE-09 | Atualização de unidade persiste no disco | PUT unidade alterando `tese` e `corpo` | stub `IRoteiroRepositorio.atualizar_unidade` | Arquivo `.md` no disco refletindo `tese` e `corpo` atualizados; releitura retorna os novos valores; campos não informados permanecem intactos | Persistência no disco confirmada por releitura | Serviço / contrato |
| TDD-ROTE-10 | ID duplicado de unidade → 409 | POST unidade com `id` já existente no livro | stub `IRoteiroRepositorio` → exceção de domínio "unidade duplicada" | HTTP 409; nenhum novo arquivo `.md` criado | Erro 409 quando `id` da unidade já existe no livro | Contrato / serviço |
| TDD-ROTE-11 | Roteiro não encontrado → 404 | Operação com `roteiro_id` inexistente | stub `IRoteiroRepositorio.ler_roteiro` → null / exceção "roteiro não encontrado" | HTTP 404 para GET/PUT/DELETE da unidade e GET do roteiro | Erro 404 consistente para roteiro ausente | Contrato / serviço |

---

## 8. Critérios de aceitação (Definition of Done)

- [ ] Toda a matriz TDD (TDD-ROTE-01 a TDD-ROTE-11) passa.
- [ ] Arquivo de unidade segue o formato `---` frontmatter `---` + `# Instrução` + corpo; parse falha com 422 quando falta campo obrigatório.
- [ ] Serialização suporta round-trip (escrever → ler → escrever) preservando ordem dos campos e conteúdo.
- [ ] Leitura de unidade distingue `gerado_disponivel = false` (sem `.gerado.md`) de `true` (com conteúdo do `.gerado.md`).
- [ ] `GET /api/roteiros/{roteiro_id}/proxima-unidade-pendente` retorna a primeira unidade sem `.gerado.md` na ordem capítulo→unidade, ou `null` quando não houver pendentes.
- [ ] Criação de capítulo grava `meta.yaml` em `./dados/roteiros/<roteiro>/<capitulo>/`.
- [ ] Criação de unidade grava `.md` com frontmatter válido; `id` duplicado → 409.
- [ ] Endpoints retornam exatamente os contratos JSON e códigos de erro (404 / 409 / 422 / 503) da Seção 6.
- [ ] Este contexto não acessa Qdrant nem NVIDIA NIM (somente filesystem de roteiros).

---

## 9. Rastreabilidade com Spec 00

| Elemento desta spec | Correspondente em `specs/00_arquitetura_e_ddd.md` |
|---------------------|---------------------------------------------------|
| `POST /api/roteiros` | Seção 2.2 (Roteirizacao — estruturação do roteiro) |
| `GET/POST/DELETE capítulos e unidades` | Seção 2.2, roteiros/roteiro_id/capítulos/unidades |
| Entidade `LivroRoteiro` (`id` = `roteiro_id`) | Seção 2.2 (agregado raiz, `roteiro_id` = slug do diretório) |
| Entidade `Capitulo` | Seção 2.2 (pasta com `meta.yaml`) |
| Entidade `Unidade` | Seção 2.2 (parágrafo; `.md` com frontmatter + corpo) |
| Frontmatter: `id`, `tese`, `rag_query`, `temas_busca`, `fontes_prioritarias`, `evidencias_obrigatorias`, `desenvolvimentos_obrigatorios`, `escopo_excluido`, `tamanho_esperado`, `# Instrução` | Seção 2.2 (frontmatter YAML obrigatório) |
| `./dados/roteiros/<roteiro>/<capitulo>/` com `meta.yaml`, `.md`, `.gerado.md` | Seção 3, árvore de diretórios |
| `IRoteiroRepositorio` | Seção 2.2: `IPortoLeitorRoteiro` + `IPortoEscritorRoteiro` |
| `ISerializadorUnidadeYamlMd` | Seção 2.2: `IPortoSerializadorFrontmatter` |
| `IValidadorEstruturaUnidade` | Seção 2.2: `IPortoValidadorEstruturaUnidade` |
| `RoteiroArquivoAdapter` | Seção 2.2: adaptador Filesystem YAML/Markdown |

---

Fim da especificação. Este documento é auto-contido e inequívoco; não contém código de aplicação.
