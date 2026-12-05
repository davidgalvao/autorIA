# Spec 03 — Bounded Context EstudioEscrita

**Projeto:** autorIA
**Contexto:** Estúdio de Escrita — geração e revisão de texto assistida por IA
**Versão:** 1.0
**Status:** Especificação de domínio e contratos (sem implementação)
**Idioma:** Português do Brasil

---

## 1. Visão Geral do Contexto

O bounded context `EstudioEscrita` é responsável pela geração de texto de unidades de roteiro (capítulos > unidades) e pela revisão cirúrgica de textos já gerados, com assistência de IA via provedor NVIDIA NIM (OpenAI SDK). É um contexto autônomo que:

- NÃO depende de banco relacional.
- Lê unidades e metadados do Filesystem (`./dados/roteiros/`) e da BibliotecarIA (Qdrant coleção `bibliotecaria_obras`).
- Escreve resultados incrementais em `./dados/roteiros/<roteiro>/<capitulo>/<unidade>.gerado.md`.
- Usa exclusivamente modelos do seletor `NVIDIA_WRITER_OPTIONS`, escolhidos na UI. A escolha no Estúdio NÃO afeta a BibliotecarIA (modelos fixos `NVIDIA_EMBED_MODEL` / `NVIDIA_CATALOG_MODEL`).

Escopo deste documento: entidades de domínio, motor de prompts, quality gate determinístico, protocolo SSE de streaming, revisão cirúrgica, persistência incremental, contratos da API e matriz de testes TDD.

---

## 2. Glossário / Linguagem Ubíqua

| Termo | Significado |
|-------|-------------|
| Roteiro | Obra/plano de escrita completo, identificado por `roteiro_id` (slug do diretório em `./dados/roteiros/`). |
| Capítulo | Pasta dentro de um roteiro. |
| Unidade | Unidade de escrita menor que um capítulo, identificada por `unidade_id`; possui `meta.yaml` (frontmatter), `.md` (fonte) e opcionalmente `.gerado.md` (saída aprovada). |
| SessaoEscrita | Registro de uma sessão de geração/revisão de uma unidade. |
| BlocoGerado | Texto gerado por uma geração de unidade, com resultado do quality gate. |
| RevisaoCirurgica | Edição orientada por comando sobre um trecho selecionado de um texto já gerado. |
| rag_query | Consulta semântica da unidade usada para recuperar trechos da BibliotecarIA (RAG). |
| frontmatter | Bloco `meta.yaml` da unidade contendo evidências, desenvolvimentos, escopo excluído, tamanho esperado e instrução. |
| Quality Gate | Validação determinística (sem LLM) que decide se um bloco gerado é APROVADO ou REPROVADO. |

---

## 3. Entidades de Domínio

Todas as entidades abaixo são de domínio (pureza de regras de negócio), sem dependência de frameworks ou persistência. Atributos são listados com tipo semântico; a escolha de tipo físico (string, datetime, etc.) cabe à camada de aplicação.

### 3.1 SessaoEscrita

Representa uma sessão de escrita para uma unidade.

| Atributo | Tipo semântico | Obrigatório | Descrição |
|----------|----------------|-------------|-----------|
| id | identificador | Sim | Identificador único da sessão. |
| roteiro_id | identificador | Sim | Roteiro ao qual a unidade pertence. |
| unidade_id | identificador | Sim | Unidade sendo escrita/revisada. |
| modelo_selecionado | string | Sim | Modelo NVIDIA NIM escolhido (deve estar em `NVIDIA_WRITER_OPTIONS`). |
| status | enum | Sim | `aguardando` \| `gerando` \| `revisando` \| `aprovado` \| `descartado`. |
| texto_antes | texto | Não | Texto da unidade antes da geração/revisão (pode estar vazio para geração de primeira versão). |
| texto_depois | texto | Não | Texto resultante após geração ou revisão. |
| created_em | timestamp | Sim | Data/hora de criação da sessão. |

**Regras de domínio:**
- Uma sessão só pode transitar para `aprovado` se o quality gate tiver resultado APROVADO para o `texto_depois`.
- Uma sessão só pode transitar para `descartado` por ação explícita do autor ou quality gate REPROVADO sem correção.
- `modelo_selecionado` deve ser um dos modelos listados em `NVIDIA_WRITER_OPTIONS`; caso contrário, a sessão é inválida.

### 3.2 BlocoGerado

Representa o resultado de uma geração de unidade submetida ao quality gate.

| Atributo | Tipo semântico | Obrigatório | Descrição |
|----------|----------------|-------------|-----------|
| unidade_id | identificador | Sim | Unidade de origem. |
| texto | texto | Sim | Texto gerado. |
| aprovado_em | timestamp | Não | Data/hora da aprovação (preenchido somente se APROVADO). |
| modelo_usado | string | Sim | Modelo NVIDIA NIM efetivamente usado na geração. |
| qualitygate_resultado | objeto | Sim | Resultado do quality gate: `status` (APROVADO \| REPROVADO) + `pendencias` (lista). |

**Regras de domínio:**
- Um `BlocoGerado` só pode ser persistido como arquivo `.gerado.md` quando `qualitygate_resultado.status == APROVADO`.
- `aprovado_em` é preenchido no momento da gravação do `.gerado.md`.
- `modelo_usado` deve coincidir com o `modelo_selecionado` da `SessaoEscrita` que originou o bloco.

### 3.3 RevisaoCirurgica

Representa uma edição cirúrgica orientada por comando sobre um trecho selecionado.

| Atributo | Tipo semântico | Obrigatório | Descrição |
|----------|----------------|-------------|-----------|
| id | identificador | Sim | Identificador único da revisão. |
| roteiro_id | identificador | Sim | Roteiro da unidade. |
| unidade_id | identificador | Sim | Unidade alvo. |
| trecho_selecionado | texto | Sim | Trecho do texto corrente selecionado para revisão. |
| comando | enum | Sim | `Aprofundar` \| `Reescrever` \| `Enxugar` \| `Checar Anacronismos` \| `prompt livre`. |
| sugestao | texto | Não | Texto sugerido pela IA (resultado do streaming). |
| status | enum | Sim | `pendente` \| `aceito` \| `descartado`. |
| texto_antes | texto | Sim | Texto da unidade antes da revisão (para Diff). |
| texto_depois | texto | Não | Texto da unidade após aplicação da sugestão (somente se aceito). |

**Regras de domínio:**
- Uma revisão nasce com status `pendente`.
- Passa para `aceito` somente por ação explícita do autor; ao aceitar, `texto_depois` substitui o conteúdo de `.gerado.md` no disco.
- Passa para `descartado` por ação explícita do autor; `.gerado.md` permanece inalterado.
- Somente revisões com status `aceito` produzem `texto_depois` persistido.

---

## 4. Motor de Prompts (Construção do Prompt de Geração)

### 4.1 Objetivo

Montar, para cada unidade, o prompt completo enviado ao modelo NVIDIA NIM do Estúdio de Escrita. O prompt deve injetar as seções abaixo, **nesta ordem explícita**, e o motor deve permitir varredura (verificação) de qual seção está faltando antes do envio.

### 4.2 Seções obrigatórias (em ordem)

| Ordem | Seção | Conteúdo | Fonte |
|-------|-------|----------|-------|
| a | Voz autoral | Português do Brasil, tratamento "você" (direto ao leitor), tom de não-ficção. | Regra fixa do contexto |
| b | Regra dura anti-anacronismo | Proibido atribuir a autores históricos fatos, invenções, tecnologias, conceitos ou eventos posteriores à data de morte do autor. Se houver risco, o modelo deve sinalizar ou evitar. | Data de morte obtida via ISNI / metadados da BibliotecarIA |
| c | Resumo das unidades anteriores já escritas | Anti-repetição: não repetir argumentos já desenvolvidos. | Unidades anteriores do mesmo roteiro com `.gerado.md` |
| d | Trechos recuperados da BibliotecarIA (RAG) | Contexto recuperado via busca semântica na coleção `bibliotecaria_obras` usando `rag_query` da unidade. | Qdrant + `NVIDIA_EMBED_MODEL` |
| e | Evidências obrigatórias | Itens do frontmatter da unidade que devem ser cobertos no texto gerado. | `meta.yaml` da unidade |
| f | Desenvolvimentos obrigatórios | Itens do frontmatter da unidade que devem ser incluídos. | `meta.yaml` da unidade |
| g | Escopo excluído | Itens do frontmatter da unidade que NÃO devem ser abordados. | `meta.yaml` da unidade |
| h | Tamanho esperado | Número de palavras/caracteres alvo. | `meta.yaml` da unidade |
| i | "# Instrução" da unidade | Instrução específica da unidade. | `meta.yaml` da unidade |

### 4.3 Regras de construção

- O motor monta o prompt dinamicamente a partir dos dados da unidade, do roteiro e da BibliotecarIA.
- O motor deve expor uma operação de **varredura de seções ausentes**: dada uma unidade, informa quais das seções (a–i) não puderam ser preenchidas (ex: `rag_query` vazio, `meta.yaml` sem evidências, ISNI sem data de morte). Essa operação é pura (não envia ao LLM).
- A ausência de uma seção obrigatória não impede o envio, mas deve ser registrada como pendência de montagem para rastreabilidade.
- O prompt final é uma única string estruturada (Markdown), com cabeçalhos claros para cada seção, sem código de aplicação.

---

## 5. Quality Gate Determinístico (Domínio)

### 5.1 Objetivo

Antes de aprovar um bloco gerado, verificar de forma **determinística, sem LLM**, se o texto atende às restrições do frontmatter e à regra anti-anacronismo. O quality gate é uma função pura: `(texto_gerado, unidade_meta, metadados_autor) => resultado`.

### 5.2 Verificações

| ID | Verificação | Critério | Resultado se falhar |
|----|-------------|----------|---------------------|
| QG-1 | Cobertura de evidências obrigatórias | Cada item de `evidencias_obrigatorias` aparece no texto gerado (por palavra-chave ou trecho). | Pendência: evidência ausente `<item>`. |
| QG-2 | Cobertura de desenvolvimentos obrigatórios | Cada item de `desenvolvimentos_obrigatorios` aparece no texto gerado. | Pendência: desenvolvimento ausente `<item>`. |
| QG-3 | Escopo excluído ausente | Nenhum item de `escopo_excluido` aparece no texto gerado. | Pendência: escopo excluído presente `<item>`. |
| QG-4 | Tamanho esperado | Tamanho do texto (palavras ou caracteres) dentro de ±20% do `tamanho_esperado`. | Pendência: tamanho fora da margem. |
| QG-5 | Detecção simples de anacronismo | Comparar anos/fatos mencionados com a data de morte do autor (ISNI/metadados). Ano posterior à morte = alerta. | Alerta (sinalizar; não bloquear por si só). |

### 5.3 Resultado

| Campo | Tipo | Descrição |
|-------|------|-----------|
| status | enum | `APROVADO` \| `REPROVADO`. |
| pendencias | lista de strings | Descrição legível de cada falha (QG-1 a QG-4). QG-5 aparece como alerta, não como pendência bloqueadora. |
| alertas | lista de strings | Sinais de anacronismo detectados (QG-5). |

**Regras de domínio:**
- `APROVADO` somente quando QG-1, QG-2, QG-3 e QG-4 passam. QG-5 pode gerar alerta sem impedir a aprovação.
- `REPROVADO` quando qualquer uma de QG-1, QG-2, QG-3 ou QG-4 falhar.
- Só um bloco com `status == APROVADO` pode ser salvo como `.gerado.md`.
- Se REPROVADO, o bloco NÃO é salvo como `.gerado.md`; o autor é notificado das pendências.

---

## 6. Protocolo SSE de Streaming

### 6.1 Endpoint de geração de unidade

`POST /api/estudio/gerar-unidade`

- Content-Type da resposta: `text/event-stream`.
- Body da requisição: `{ roteiro_id, unidade_id, modelo_selecionado }`.
- O frontend consome SSE e exibe o texto crescendo em tempo real.

### 6.2 Eventos SSE (em ordem)

| Evento | Payload | Significado |
|--------|---------|-------------|
| `iniciado` | `{ unidade, modelo, timestamp }` | Sessão iniciada; status `gerando`. |
| `fragmento` | `{ delta }` | Delta de texto gerado, enviado aos poucos pelo streaming da NVIDIA NIM. Pode ocorrer zero ou mais vezes. |
| `qualitygate` | `{ status: APROVADO\|REPROVADO, pendencias: [...], alertas: [...] }` | Resultado do quality gate sobre o texto acumulado. |
| `concluido` | `{ texto_final_aprovado, unidade_id }` | Geração finalizada e aprovada; texto pronto para salvar. |
| `erro` | `{ mensagem, codigo }` | Erro na geração (ex: 502 NIM indisponível). Encerra o stream. |

**Regras de fluxo:**
- Ordem obrigatória: `iniciado` → (`fragmento`)* → `qualitygate` → (`concluido` \| `erro`).
- Se `qualitygate` for REPROVADO, o bloco não é salvo como `.gerado.md`; o evento `concluido` NÃO é enviado com status de aprovação; o autor é notificado das pendências.
- Se o NVIDIA NIM estiver indisponível, enviar evento `erro` com código 502 e encerrar o stream.

---

## 7. Revisão Cirúrgica (Pós-Liberação)

### 7.1 Endpoint

`POST /api/estudio/revisar-cirurgico`

- Body: `{ roteiro_id, unidade_id, trecho_selecionado, comando, modelo_selecionado }`.
- `comando`: `Aprofundar` \| `Reescrever` \| `Enxugar` \| `Checar Anacronismos` \| `prompt livre`.

### 7.2 Fluxo

1. Recupera o texto corrente da unidade (arquivo `.gerado.md` no disco).
2. Monta prompt de revisão com o `trecho_selecionado` e o `comando`.
3. Stream via SSE da sugestão.
4. Eventos SSE: `sugestao` (delta) e `concluido` com `texto_antes` e `texto_depois` para Diff.

### 7.3 Eventos SSE

| Evento | Payload | Significado |
|--------|---------|-------------|
| `sugestao` | `{ delta }` | Delta da sugestão de revisão, enviado aos poucos. |
| `concluido` | `{ texto_antes, texto_depois }` | Revisão finalizada; dados para Diff Antes vs. Depois. |

### 7.4 Aceite / Descarte

- Frontend exibe Diff (Antes vs. Depois) com opções: **Aceitar** ou **Descartar**.
- **Aceitar:** substitui o conteúdo de `.gerado.md` por `texto_depois`; revisão transita para `aceito`.
- **Descartar:** mantém `.gerado.md` inalterado; revisão transita para `descartado`.
- O sistema deve permitir continuar o livro de onde parou (ler últimas unidades com `.gerado.md`, retomar próxima sem `.gerado.md`).
- Nunca sobrescrever um `.gerado.md` aprovado sem aceitação explícita do autor na revisão cirúrgica.

---

## 8. Persistência Incremental

### 8.1 Localização dos arquivos

- Unidade aprovada: `./dados/roteiros/<roteiro>/<capitulo>/<unidade>.gerado.md`.
- Fonte da unidade: `./dados/roteiros/<roteiro>/<capitulo>/<unidade>.md` + `meta.yaml`.
- Fontes da BibliotecarIA: `./dados/fontes/<slug-autor>/<slug-obra>/` (PDF + `metadados.json`).

### 8.2 Regras

- Cada unidade aprovada é salva como `.gerado.md` somente após quality gate APROVADO.
- O sistema deve permitir continuar o livro de onde parou: lista as últimas unidades com `.gerado.md` e identifica a próxima unidade sem `.gerado.md` como ponto de retomada.
- Nunca sobrescrever um `.gerado.md` aprovado sem aceitação explícita do autor na revisão cirúrgica.
- Sessões e revisões são registradas em memória/camada de aplicação para histórico (não há banco relacional neste contexto).

---

## 9. Contratos da API

### 9.1 POST /api/estudio/gerar-unidade (streaming SSE)

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| roteiro_id | string | Sim | Identificador do roteiro. |
| unidade_id | string | Sim | Identificador da unidade. |
| modelo_selecionado | string | Sim | Modelo do Estúdio (deve estar em `NVIDIA_WRITER_OPTIONS`). |

Resposta: `text/event-stream` com eventos da seção 6.

### 9.2 POST /api/estudio/revisar-cirurgico (streaming SSE)

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| roteiro_id | string | Sim | Identificador do roteiro. |
| unidade_id | string | Sim | Identificador da unidade. |
| trecho_selecionado | string | Sim | Trecho selecionado para revisão. |
| comando | enum | Sim | `Aprofundar` \| `Reescrever` \| `Enxugar` \| `Checar Anacronismos` \| `prompt livre`. |
| modelo_selecionado | string | Sim | Modelo do Estúdio. |

Resposta: `text/event-stream` com eventos da seção 7.

### 9.3 GET /api/estudio/modelos

Lista modelos disponíveis do Estúdio de Escrita (lê `NVIDIA_WRITER_OPTIONS`).

Resposta (exemplo):
```json
{
  "default": "meta/llama-3.3-70b-instruct",
  "options": ["meta/llama-3.3-70b-instruct","qwen/qwen3-235b-a22b","deepseek-ai/deepseek-v3.2"]
}
```

### 9.4 GET /api/estudio/sessoes/{roteiro_id}

Histórico de sessões de escrita de um roteiro.

Resposta (exemplo): lista de objetos `SessaoEscrita` (id, unidade_id, modelo_selecionado, status, created_em).

### 9.5 Códigos de erro

| Código | Situação |
|--------|----------|
| 404 | Unidade não encontrada. |
| 409 | Unidade já aprovada sem revisão (tentativa de regeração sem revisão cirúrgica). |
| 422 | Quality gate reprovado (pendências listadas). |
| 502 | NVIDIA NIM indisponível. |

---

## 10. Matriz de Testes TDD

| ID | Cenário | Entrada | Mock/Stub | Saída esperada | Critério de aceitação | Tipo |
|----|---------|---------|-----------|----------------|-----------------------|------|
| TDD-01 | Montagem do prompt inclui voz autoral | Unidade válida | Motor de prompts (estático) | Prompt contém "português do Brasil", "você" e tom de não-ficção | Prompt montado inclui as seções (a) com essas características | Unit |
| TDD-02 | Prompt inclui regra anti-anacronismo com data de morte do autor | Unidade com autor com ISNI | Stub ISNI → data de morte | Prompt contém a data de morte do autor e proibição de fatos posteriores | Regra (b) presente com data concreta do ISNI | Unit |
| TDD-03 | Prompt inclui resumo das unidades anteriores | Roteiro com 2 unidades geradas | Stub filesystem com `.gerado.md` das anteriores | Prompt contém resumo das unidades anteriores | Seção (c) preenchida com conteúdo das unidades prévias | Unit |
| TDD-04 | Prompt inclui trechos RAG da BibliotecarIA | Unidade com `rag_query` | Stub Qdrant → trechos semânticos | Prompt contém trechos recuperados da coleção `bibliotecaria_obras` | Seção (d) preenchida com resultados do stub RAG | Unit |
| TDD-05 | Prompt inclui evidências, desenvolvimentos, escopo excluído, tamanho, instrução | Unidade com `meta.yaml` completo | Stub `meta.yaml` | Prompt contém as seções (e)–(i) preenchidas | Todas as seções obrigatórias presentes no prompt | Unit |
| TDD-06 | Varredura detecta seção faltando | Unidade sem `rag_query` e sem ISNI | Motor de prompts | Relatório de seções ausentes: (b) e/ou (d) | Operação pura lista seções faltantes sem enviar ao LLM | Unit |
| TDD-07 | Quality Gate APROVADO | Texto cobre todas as evidências e desenvolvimentos, sem escopo excluído, tamanho dentro de ±20% | frontmatter fixo | `{ status: APROVADO, pendencias: [] }` | Todas QG-1 a QG-4 passam | Unit |
| TDD-08 | Quality Gate REPROVADO por evidência faltante | Texto sem uma evidência obrigatória | frontmatter com evidências | `{ status: REPROVADO, pendencias: ["evidência ausente X"] }` | QG-1 falha → REPROVADO com pendência | Unit |
| TDD-09 | Quality Gate REPROVADO por escopo excluído presente | Texto contém item de escopo excluído | frontmatter com escopo excluído | `{ status: REPROVADO, pendencias: ["escopo excluído presente X"] }` | QG-3 falha → REPROVADO | Unit |
| TDD-10 | Quality Gate alerta de anacronismo (não bloqueia) | Texto cita ano posterior à morte do autor | ISNI com data de morte | `{ status: APROVADO, alertas: ["anacronismo: ano Y"] }` | QG-5 gera alerta sem impedir aprovação | Unit |
| TDD-11 | SSE ordem de eventos: iniciado → fragmento(s) → qualitygate → concluido | Requisição de geração | Stub NIM streaming | Eventos SSE na ordem exata | Ordem respeitada; `concluido` só após `qualitygate` APROVADO | Integração (SSE) |
| TDD-12 | SSE qualitygate REPROVADO não salva .gerado.md | Geração com texto incompleto | Stub NIM + frontmatter | Stream termina com `qualitygate` REPROVADO, sem `concluido` aprovado | Nenhum `.gerado.md` gravado | Integração |
| TDD-13 | Revisão cirúrgica "Enxugar" produz texto_depois menor | Texto + comando "Enxugar" | Stub NIM | `texto_depois.length < texto_antes.length` | Difíce: sugestão reduz o texto | Unit |
| TDD-14 | Revisão cirúrgica "Checar Anacronismos" sinaliza anos pós-morte | Texto com ano posterior à morte | ISNI + stub NIM | `texto_depois` sinaliza anacronismos | QG-5 aplicado na revisão | Unit |
| TDD-15 | Diff Antes vs. Depois retornado | Revisão concluída | — | Evento `concluido` com `texto_antes` e `texto_depois` | Frontend pode render Diff | Integração |
| TDD-16 | Aceite substitui .gerado.md; descarte mantém inalterado | Revisão aceita / descartada | Filesystem stub | Aceito → `.gerado.md` atualizado; descartado → inalterado | Regra de persistência respeitada | Integração |
| TDD-17 | Listar modelos retorna NVIDIA_WRITER_OPTIONS | GET /api/estudio/modelos | Env `NVIDIA_WRITER_OPTIONS` | Lista igual à variável de ambiente | `options` confere com `NVIDIA_WRITER_OPTIONS` | Unit |
| TDD-18 | Continuar de onde parou: próxima unidade sem .gerado.md | Roteiro com algumas unidades geradas | Filesystem stub | Retorna a próxima unidade sem `.gerado.md` | Ponto de retomada correto | Unit |
| TDD-19 | NIM indisponível → erro SSE 502 | Requisição de geração | Stub NIM com falha | Evento `erro` com código 502; stream encerrado | Erro SSE 502 | Integração |
| TDD-20 | 409 unidade já aprovada sem revisão | Tentativa de gerar unidade já com `.gerado.md` | — | HTTP 409 | Bloqueia regeração direta | Contrato |
| TDD-21 | 404 unidade não encontrada | `unidade_id` inexistente | — | HTTP 404 | Unidade ausente | Contrato |
| TDD-22 | 422 quality gate reprovado | Geração reprovada | — | HTTP 422 com pendências | Pendências expostas | Contrato |
| TDD-23 | Modelo selecionado fora de NVIDIA_WRITER_OPTIONS é inválido | `modelo_selecionado` não listado | — | Sessão inválida / erro | Somente modelos da lista | Unit |

---

## 11. Regras Transversais (Não-Funcionais de Domínio)

1. **Sem banco relacional:** este contexto persiste apenas em Filesystem (`.gerado.md`, `meta.yaml`, `.md`) e lê da BibliotecarIA (Qdrant + `./dados/fontes/`).
2. **Modelos do Estúdio isolados:** a seleção de modelo no Estúdio de Escrita usa exclusivamente `NVIDIA_WRITER_OPTIONS` / `NVIDIA_WRITER_DEFAULT` e nunca altera `NVIDIA_EMBED_MODEL` nem `NVIDIA_CATALOG_MODEL` da BibliotecarIA.
3. **Streaming sempre via SSE:** geração e revisão cirúrgica expõem `text/event-stream`.
4. **Quality gate é determinístico e sem LLM:** nenhuma decisão de aprovação/reprovação depende de chamada ao modelo.
5. **Somente APROVADO vira `.gerado.md`:** e somente por gravação direta (geração) ou aceite explícito (revisão cirúrgica).
6. **Não sobrescrever aprovado sem aceite:** um `.gerado.md` existente só é modificado via revisão cirúrgica com aceite do autor.
7. **Retomada incremental:** o sistema deve identificar a próxima unidade sem `.gerado.md` para continuar o livro de onde parou.

---

## 12. Critérios de Aceitação do Contexto (Resumo Verificável)

- [] O motor de prompts monta as seções (a)–(i) nesta ordem e expor varredura de seções ausentes.
- [ ] O quality gate é uma função pura, determinística, sem LLM, implementando QG-1 a QG-5.
- [ ] Somente blocos APROVADOS são salvos como `.gerado.md`.
- [ ] SSE de geração envia eventos na ordem `iniciado → fragmento* → qualitygate → (concluido \| erro)`.
- [ ] SSE de revisão envia `sugestao* → concluido(texto_antes, texto_depois)`.
- [ ] Aceite da revisão substitui `.gerado.md`; descarte o mantém inalterado.
- [ ] API expõe os 4 contratos com os códigos de erro 404 / 409 / 422 / 502.
- [ ] Listar modelos retorna exatamente `NVIDIA_WRITER_OPTIONS`.
- [ ] Retomada incremental identifica a próxima unidade sem `.gerado.md`.
- [ ] Toda a matriz TDD (TDD-01 a TDD-23) passa.

---

*Fim da especificação. Este documento é auto-contido e não contém código de implementação.*
