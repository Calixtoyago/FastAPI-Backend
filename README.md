# Sistema Bancário — API REST (FastAPI)

API REST para um sistema bancário simplificado, cobrindo usuários, contas bancárias, cartões de crédito e movimentações financeiras, com auditoria de mudanças de estado. Construída com FastAPI, SQLAlchemy 2.0, Pydantic v2, PostgreSQL e Alembic, em arquitetura de quatro camadas e totalmente conteinerizada com Docker.

---

## Sumário

1. [Descrição do Domínio](#1-descrição-do-domínio)
2. [Diagrama ER](#2-diagrama-er)
3. [Como Rodar Localmente](#3-como-rodar-localmente)
4. [Arquitetura e Estrutura de Pastas](#4-arquitetura-e-estrutura-de-pastas)
5. [Migrations](#5-migrations)
6. [Regras de Negócio](#6-regras-de-negócio)
7. [Decisões de Design Relevantes](#7-decisões-de-design-relevantes)
8. [Tratamento de Erros](#8-tratamento-de-erros)
9. [Endpoints](#9-endpoints)
10. [Limitações Conhecidas](#10-limitações-conhecidas)

---

## 1. Descrição do Domínio

O sistema modela um banco simplificado com quatro entidades de domínio e uma tabela técnica de auditoria.

- **Usuário** — quem usa o sistema; ponto de entrada para tudo. Identificado por CPF e email únicos.
- **Conta Bancária** — o usuário não tem conta diretamente: ele *possui* uma conta bancária, que tem comportamento próprio (saldo, status, ciclo de vida). Um usuário pode ter várias contas.
- **Cartão** — vinculado a uma conta, com limite e ciclo de vida independentes. Compras afetam o `limite_usado` do cartão, não o saldo da conta — o saldo só é tocado quando o cartão é pago.
- **Transação** — captura toda movimentação financeira (depósito, saque, transferência, compra no cartão, pagamento de cartão e estorno). É o coração das regras de negócio.
- **Auditoria** — tabela técnica que registra criações e mudanças de estado das entidades de domínio.

O domínio atende aos critérios de complexidade exigidos: quatro entidades com relacionamentos não triviais (incluindo auto-relacionamento no estorno e duas FKs distintas para a mesma tabela na transferência), estados de ciclo de vida em três entidades, regras que dependem do estado de outras entidades, e cálculos derivados (saldo da conta, limite disponível do cartão).

### Máquinas de estado

**Conta** (`ContaStatus`):
```
ATIVA ──(saldo negativo após saque/transferência)──► BLOQUEADA
BLOQUEADA ──(depósito/recebimento zera o negativo)──► ATIVA
ATIVA/BLOQUEADA ──(encerramento, saldo == 0)──► ENCERRADA   ← terminal
```

**Cartão** (`CartaoStatus`):
```
ATIVO ──(limite esgotado)──► LIMITE_ATINGIDO
ATIVO ◄──(bloquear/desbloquear)──► BLOQUEADO
LIMITE_ATINGIDO ──(pagamento total)──► ATIVO
ATIVO/BLOQUEADO ──(cancelamento)──► CANCELADO   ← terminal
```

**Transação** (`TransacaoStatus`):
```
CONCLUIDA ──(estorno de compra concluída)──► ESTORNADA
```

Os estados terminais (`ENCERRADA`, `CANCELADO`) não aceitam transições de saída — reabrir significaria recriar a entidade, não transicioná-la.

---

## 2. Diagrama ER

```
┌─────────────┐         ┌──────────────────┐         ┌──────────────┐
│   USUARIO   │ 1     N │  CONTA_BANCARIA  │ 1     N │    CARTAO    │
│─────────────│────────<│──────────────────│────────<│──────────────│
│ id (PK)     │         │ id (PK)          │         │ id (PK)      │
│ nome        │         │ usuario_id (FK)  │         │ conta_id(FK) │
│ email (U)   │         │ saldo            │         │ numero_cartao│
│ cpf (U)     │         │ numero_conta (U) │         │ limite_total │
└─────────────┘         │ status           │         │ limite_usado │
                        └──────────────────┘         │ status       │
                              ▲   ▲                   └──────────────┘
              conta_origem_id │   │ conta_destino_id          ▲
                              │   │                  cartao_id │
                        ┌─────┴───┴──────────────────────────┴────┐
                        │              TRANSACAO                   │
                        │  (Single Table Inheritance, tipo=disc.) │
                        │─────────────────────────────────────────│
                        │ id (PK)                                  │
                        │ tipo, valor, status, created_at          │
                        │ conta_origem_id (FK, null)               │
                        │ conta_destino_id (FK, null)              │
                        │ cartao_id (FK, null)                     │
                        │ compra_id (FK → transacao.id, null) ◄─┐  │
                        └───────────────────────────────────────┘  │
                                  │ estorno → compra (auto-ref)     │
                                  └─────────────────────────────────┘

┌──────────────────────────────────────────────┐
│                  AUDITORIA                     │  (tabela técnica, sem FK)
│ id, tabela, registro_id, acao,                 │
│ campo_alterado, valor_antes, valor_depois, ... │
└──────────────────────────────────────────────┘

(U) = unique     PK = chave primária     FK = chave estrangeira
```

### Detalhe das entidades

| entidade | campos |
|---|---|
| **USUARIO** `usuarios` | `id` PK · `nome` String(100) · `email` String(200) unique/index · `cpf` String(11) unique/index |
| **CONTA_BANCARIA** `conta_bancaria` | `id` PK · `usuario_id` FK · `saldo` Numeric(12,2) default 0.00 · `numero_conta` String(20) unique/index · `status` Enum default ATIVA |
| **CARTAO** `cartao` | `id` PK · `conta_id` FK · `numero_cartao` String(16) unique/index · `limite_total` Numeric(12,2) · `limite_usado` Numeric(12,2) default 0.00 · `status` Enum default ATIVO |
| **TRANSACAO** `transacao` | `id` PK · `tipo` Enum · `valor` Numeric(12,2) · `status` Enum default CONCLUIDA · `created_at` · `conta_origem_id`/`conta_destino_id`/`cartao_id`/`compra_id` FKs nullable |
| **AUDITORIA** `auditoria` | `id` PK · `tabela` Enum · `registro_id` Integer · `acao` Enum (CREATE/UPDATE/DELETE) · `campo_alterado` · `valor_antes` · `valor_depois` · `created_at` |

A `TRANSACAO` usa **Single Table Inheritance**: uma única tabela com `tipo` como discriminador e seis subtipos. As FKs específicas de cada tipo são nullable, e a obrigatoriedade por tipo é garantida por `CheckConstraint` no banco (ex.: `SAQUE` exige `conta_origem_id`, `ESTORNO` exige `compra_id`).

---

## 3. Como Rodar Localmente

### Pré-requisitos
Docker e Docker Compose instalados.

### Passos

```bash
# 1. Clone o repositório e entre na pasta
git clone <url-do-repositorio>
cd FastAPI-Backend-main

# 2. Crie o .env a partir do modelo e ajuste os valores
cp .env.example .env

# 3. Suba a aplicação (API + PostgreSQL) com um único comando
docker compose up --build

# 4. Em outro terminal, aplique as migrations
docker compose exec api alembic upgrade head
```

Depois disso:

- **Documentação interativa (Swagger):** http://localhost:8000/docs
- **Health check:** http://localhost:8000/

### Variáveis de ambiente (`.env`)

| variável | descrição |
|---|---|
| `DATABASE_URL` | string de conexão com o banco (dentro do Docker, host = `db`) |
| `PORT` | porta exposta da API |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | credenciais do PostgreSQL usadas pelo serviço `db` |

> Dentro do Docker, a `DATABASE_URL` é montada pelo `docker-compose.yml` apontando para o serviço `db`. O valor no `.env` vale para execução fora do compose.

### Roteiro de teste sugerido (no `/docs`)

A ordem importa por causa das dependências entre entidades:

```
1. POST /usuarios/                   → cria um usuário
2. POST /contas/                     → cria uma conta (cpf + email)
3. POST /transacoes/deposito         → coloca saldo na conta
4. POST /cartoes/                    → cria um cartão na conta
5. POST /transacoes/compra           → usa o limite do cartão
6. POST /transacoes/pagamento-cartao → paga o total usado
7. POST /transacoes/estorno          → estorna uma compra concluída
```

---

## 4. Arquitetura e Estrutura de Pastas

Quatro camadas com responsabilidades estritas:

- **routers** — recebem a requisição, validam o schema e chamam o service. Não contêm regra de negócio nem SQL.
- **schemas** (Pydantic v2) — validam formato de entrada/saída (`EmailStr`, CPF com 11 dígitos, `valor > 0`).
- **services** — contêm todas as regras de negócio e controlam a transação (commit).
- **repositories** — executam o acesso a dados; não validam regra de negócio.

```
FastAPI-Backend-main/
├── app/
│   ├── main.py                 # inicializa o FastAPI e registra os routers
│   ├── core/exceptions.py      # exceção de domínio + handler global
│   ├── models/models.py        # modelos SQLAlchemy + enums + constraints
│   ├── schemas/                # schemas Pydantic v2
│   ├── repositories/           # acesso a dados (inclui auditoria)
│   ├── services/               # regras de negócio (inclui auditoria)
│   └── routers/                # endpoints HTTP
├── migrations/versions/        # 4 migrations incrementais (Alembic)
├── database.py                 # sessão SQLAlchemy e get_db
├── Dockerfile
├── docker-compose.yml          # serviços api + db (postgres)
├── alembic.ini
├── requirements.txt
├── .env.example
├── regras_de_negocio.md        # RNs no formato do enunciado (também abaixo)
├── padronizacao_excecoes.md    # guia do tratamento de erros
└── README.md
```

### Padrão Unit of Work

Os repositories de mutação **não dão commit** — apenas registram as alterações na sessão. O service finaliza com **um único `commit`** ao fim da operação. Isso garante atomicidade em operações que tocam várias entidades: encerrar uma conta com vários cartões, ou uma transferência que altera saldo de duas contas e ainda grava auditoria, tudo é confirmado de uma vez (ou nada é, em caso de erro). Para criação de transações, o repository usa `db.flush()` para gerar o `id` (necessário à auditoria) sem fechar a transação.

---

## 5. Migrations

Quatro migrations incrementais que contam a evolução do entendimento do domínio (cadeia `1 → 2 → 3 → 4`):

| # | revisão | conteúdo | justificativa |
|---|---|---|---|
| 1 | `c33367bd41af` | estrutura inicial: `usuarios`, `conta_bancaria`, `cartao`, `transacao` | base do domínio |
| 2 | `e4136546c62a` | adiciona em `transacao` as FKs por tipo + os `CheckConstraint` de obrigatoriedade | necessidade descoberta ao modelar as regras de cada tipo de transação |
| 3 | `cc9d9ebb8be8` | cria a tabela `auditoria` | rastrear histórico de mudanças de estado, identificado após implementar as entidades |
| 4 | `ab38c496813d` | ajuste de nullability nas colunas da `transacao` | refinamento da modelagem STI após implementar os fluxos |

Aplicar do zero: `docker compose exec api alembic upgrade head`.

---

## 6. Regras de Negócio

As regras estão no formato do enunciado (Identificador, Nome, Gatilho, Pré-condição, Ação, Violação), ordenadas por número. Erros de negócio respondem **HTTP 422** (salvo indicação) com o payload padronizado `{ "error", "message", "details" }` descrito na seção [Tratamento de Erros](#8-tratamento-de-erros).

### RN-001
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-001 |
| **Nome** | CPF e email únicos por usuário |
| **Gatilho** | Ao criar um usuário (`POST /usuarios/`) |
| **Pré-condição** | Já existe usuário com o mesmo `cpf` ou o mesmo `email` |
| **Ação** | Não criar o usuário; abortar |
| **Violação** | HTTP 422 — `{ "error": "CPF_ALREADY_EXISTS", "message": "CPF já cadastrado.", "details": { "cpf": "..." } }` (ou `EMAIL_ALREADY_EXISTS`) |

### RN-002
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-002 |
| **Nome** | Conta inativa não pode ter cartão criado |
| **Gatilho** | Ao criar um cartão (`POST /cartoes/`) |
| **Pré-condição** | `conta.status != ATIVA` |
| **Ação** | Não criar o cartão |
| **Violação** | HTTP 422 — `{ "error": "INACTIVE_ACCOUNT", "message": "Conta não está ativa.", "details": { "numero_conta": "...", "status": "..." } }` |

### RN-003
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-003 |
| **Nome** | Transferência deve ser entre contas distintas |
| **Gatilho** | Ao criar uma `TRANSFERENCIA` (`POST /transacoes/transferencia`) |
| **Pré-condição** | `conta_origem == conta_destino` (mesmo número) |
| **Ação** | Rejeitar a transferência |
| **Violação** | HTTP 422 — `{ "error": "SAME_ACCOUNT_TRANSFER", "message": "Origem e destino devem ser contas diferentes.", "details": { "numero_conta": "..." } }` |

### RN-004
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-004 |
| **Nome** | Cartão não-ativo não permite compras |
| **Gatilho** | Ao criar uma `COMPRA_CARTAO` (`POST /transacoes/compra`) |
| **Pré-condição** | `cartao.status != ATIVO` (bloqueado, cancelado ou limite atingido) |
| **Ação** | Rejeitar a compra |
| **Violação** | HTTP 422 — `{ "error": "CARD_NOT_ACTIVE", "message": "Cartão não está ativo.", "details": { "numero_cartao": "...", "status": "..." } }` |

### RN-005
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-005 |
| **Nome** | Cartão cancelado é estado terminal |
| **Gatilho** | Ao bloquear, desbloquear ou cancelar um cartão |
| **Pré-condição** | `cartao.status == CANCELADO` |
| **Ação** | Rejeitar qualquer transição |
| **Violação** | HTTP 422 — `{ "error": "CARD_PERMANENTLY_CANCELLED", "message": "Cartão cancelado não pode ser alterado.", "details": { "numero_cartao": "..." } }` |

### RN-006
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-006 |
| **Nome** | Limite do cartão não pode ser ultrapassado |
| **Gatilho** | Ao criar uma `COMPRA_CARTAO` |
| **Pré-condição** | `cartao.limite_usado + valor > cartao.limite_total` |
| **Ação** | Rejeitar a compra |
| **Violação** | HTTP 422 — `{ "error": "CARD_LIMIT_EXCEEDED", "message": "Compra excede o limite do cartão.", "details": { "limite_total": "...", "limite_usado": "...", "disponivel": "...", "valor": "..." } }` |

### RN-007
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-007 |
| **Nome** | Estorno só de compra concluída |
| **Gatilho** | Ao criar um `ESTORNO` (`POST /transacoes/estorno`) |
| **Pré-condição** | `compra.status != CONCLUIDA` |
| **Ação** | Rejeitar o estorno |
| **Violação** | HTTP 422 — `{ "error": "INVALID_REFUND_TARGET", "message": "Só é possível estornar uma compra concluída.", "details": { "compra_id": ..., "status": "..." } }` |

### RN-008
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-008 |
| **Nome** | Estorno duplo não permitido |
| **Gatilho** | Ao criar um `ESTORNO` |
| **Pré-condição** | Já existe um `ESTORNO` com o mesmo `compra_id` |
| **Ação** | Rejeitar o segundo estorno |
| **Violação** | HTTP 422 — `{ "error": "REFUND_ALREADY_PROCESSED", "message": "Esta compra já foi estornada.", "details": { "compra_id": ... } }` |

### RN-009
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-009 |
| **Nome** | Conta encerrada não recebe nem envia movimentações |
| **Gatilho** | Ao criar `DEPOSITO`, `SAQUE` ou `TRANSFERENCIA` envolvendo a conta |
| **Pré-condição** | `conta.status == ENCERRADA` (origem ou destino) |
| **Ação** | Rejeitar a operação |
| **Violação** | HTTP 422 — `{ "error": "ACCOUNT_CLOSED", "message": "Conta está encerrada.", "details": { "numero_conta": "..." } }` |

### RN-010
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-010 |
| **Nome** | Compra que esgota o limite muda o status do cartão |
| **Gatilho** | Ao concluir uma `COMPRA_CARTAO` |
| **Pré-condição** | `cartao.limite_usado + valor == cartao.limite_total` |
| **Ação** | Atualizar `cartao.status` para `LIMITE_ATINGIDO` |
| **Violação** | Não aplicável (ação automática) |

### RN-011
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-011 |
| **Nome** | Pagamento restaura limite e status do cartão |
| **Gatilho** | Ao concluir uma `PAGAMENTO_CARTAO` |
| **Pré-condição** | Pagamento válido processado |
| **Ação** | Zerar `cartao.limite_usado` e, se estava `LIMITE_ATINGIDO`, voltar a `ATIVO` |
| **Violação** | Não aplicável (ação automática) |

### RN-012
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-012 |
| **Nome** | Encerramento de conta cancela cartões vinculados |
| **Gatilho** | Ao encerrar uma conta (`PATCH /contas/.../encerrar`) |
| **Pré-condição** | Existem cartões da conta com status diferente de `CANCELADO` |
| **Ação** | Cancelar todos os cartões vinculados, no mesmo commit do encerramento |
| **Violação** | Não aplicável (ação automática) |

### RN-013
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-013 |
| **Nome** | Saldo negativo bloqueia a conta automaticamente |
| **Gatilho** | Ao concluir um `SAQUE` ou `TRANSFERENCIA` (lado origem) |
| **Pré-condição** | `conta.saldo < 0` após aplicar a operação |
| **Ação** | Atualizar `conta.status` para `BLOQUEADA` |
| **Violação** | Não aplicável (ação automática — "cheque especial") |

### RN-014
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-014 |
| **Nome** | Saldo positivo desbloqueia a conta automaticamente |
| **Gatilho** | Ao concluir um `DEPOSITO` ou receber uma `TRANSFERENCIA` |
| **Pré-condição** | `conta.status == BLOQUEADA` e `conta.saldo >= 0` após a operação |
| **Ação** | Atualizar `conta.status` para `ATIVA` |
| **Violação** | Não aplicável (ação automática) |

### RN-015
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-015 |
| **Nome** | Conta bloqueada não envia dinheiro nem usa cartão |
| **Gatilho** | Ao criar `TRANSFERENCIA`, `SAQUE` ou `COMPRA_CARTAO` |
| **Pré-condição** | `conta.status == BLOQUEADA` (origem, ou conta do cartão) |
| **Ação** | Rejeitar a operação |
| **Violação** | HTTP 422 — `{ "error": "ACCOUNT_BLOCKED", "message": "Conta está bloqueada.", "details": { "numero_conta": "..." } }` |

### RN-016
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-016 |
| **Nome** | Encerramento exige saldo zerado |
| **Gatilho** | Ao encerrar uma conta (`PATCH /contas/.../encerrar`) |
| **Pré-condição** | `conta.saldo != 0` |
| **Ação** | Não encerrar; abortar |
| **Violação** | HTTP 422 — `{ "error": "ACCOUNT_HAS_BALANCE", "message": "Conta possui saldo restante.", "details": { "saldo_atual": "..." } }` |

### RN-017
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-017 |
| **Nome** | Valor de qualquer transação deve ser positivo |
| **Gatilho** | Ao criar qualquer transação |
| **Pré-condição** | `valor <= 0` |
| **Ação** | Rejeitar a transação |
| **Violação** | HTTP 422 — `{ "error": "INVALID_TRANSACTION_VALUE", "message": "Valor deve ser maior que zero.", "details": { "valor": "..." } }`. Garantida em duas camadas: `@field_validator` (Pydantic) e `CheckConstraint("valor > 0")` no banco |

### RN-018
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-018 |
| **Nome** | Pagamento do cartão deve ser pelo total do limite usado |
| **Gatilho** | Ao criar uma `PAGAMENTO_CARTAO` |
| **Pré-condição** | `valor != cartao.limite_usado` |
| **Ação** | Rejeitar o pagamento |
| **Violação** | HTTP 422 — `{ "error": "INVALID_PAYMENT_AMOUNT", "message": "Pagamento deve ser pelo valor total usado.", "details": { "limite_usado": "...", "valor_informado": "..." } }` |

### RN-019
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-019 |
| **Nome** | Cartão com limite em aberto não pode ser cancelado |
| **Gatilho** | Ao cancelar um cartão (`PATCH /cartoes/.../cancelar`) |
| **Pré-condição** | `cartao.limite_usado > 0` |
| **Ação** | Rejeitar; exigir pagamento total antes do cancelamento |
| **Violação** | HTTP 422 — `{ "error": "CARD_HAS_OUTSTANDING_LIMIT", "message": "Cartão com limite em aberto não pode ser cancelado.", "details": { "limite_usado": "..." } }` |

### RN-020
| Campo | Conteúdo |
|---|---|
| **Identificador** | RN-020 |
| **Nome** | Estorno que libera limite reativa o cartão |
| **Gatilho** | Ao concluir um `ESTORNO` cujo valor é devolvido ao `limite_usado` |
| **Pré-condição** | `cartao.status == LIMITE_ATINGIDO` e o novo `limite_usado` fica abaixo do `limite_total` |
| **Ação** | Atualizar `cartao.status` para `ATIVO` |
| **Violação** | Não aplicável (ação automática) |

### Resumo por camada

| camada / arquivo | regras |
|---|---|
| `usuarios_service` | RN-001 |
| `conta_bancaria_service` | RN-012, RN-016 |
| `cartao_service` | RN-002, RN-005, RN-019 |
| `transacao_service` — depósito | RN-009, RN-014, RN-017 |
| `transacao_service` — saque | RN-009, RN-013, RN-015, RN-017 |
| `transacao_service` — transferência | RN-003, RN-009, RN-013, RN-014, RN-015, RN-017 |
| `transacao_service` — compra | RN-004, RN-006, RN-010, RN-015, RN-017 |
| `transacao_service` — pagamento | RN-011, RN-017, RN-018 |
| `transacao_service` — estorno | RN-007, RN-008, RN-020 |

**Garantida no banco (defesa em profundidade):** RN-017 via `CheckConstraint`; obrigatoriedade de colunas por tipo de transação via `CheckConstraint`; unicidade de CPF/email/numero_conta/numero_cartao via índices `unique`.

---

## 7. Decisões de Design Relevantes

**Single Table Inheritance para transações.** Uma única tabela `transacao` com `tipo` como discriminador, em vez de tabela física por subtipo. As colunas específicas são nullable, e a obrigatoriedade por tipo é garantida por `CheckConstraint` no banco — a integridade não depende só da aplicação. Vantagem: listagem simples e um único ponto de evolução; custo: colunas nullable convivendo na mesma tabela, mitigado pelas constraints.

**Commit no service (Unit of Work).** Atomicidade em operações multi-entidade. Os repositories só encenam as mudanças; o service controla a transação. Para criação de transações, o repository usa `db.flush()` para gerar o `id` (necessário à auditoria) sem fechar a transação.

**Cheque especial em vez de rejeição por saldo.** Saque e transferência *podem* deixar o saldo negativo; a conta é bloqueada automaticamente (RN-013) e desbloqueada ao zerar o negativo (RN-014). O sistema reage ao resultado em vez de rejeitar a operação. **Exceção consciente:** o pagamento de cartão exige saldo suficiente — por ser quitação de dívida, não usa cheque especial.

**`limite_atingido` como estado explícito.** Em vez de derivar `limite_usado == limite_total` em runtime, o estado é materializado para facilitar filtros; a consistência é mantida pela camada de serviço.

**Pagamento de cartão sempre total.** Não há pagamento parcial (RN-018), o que simplifica a transição `LIMITE_ATINGIDO → ATIVO` (RN-011).

**Validação dividida entre schema e service.** Invariantes locais (CPF, `valor > 0`, formato de email) ficam no Pydantic; regras que dependem do estado do banco (saldo, status, duplicidade) ficam no service.

**Estorno: destino do valor depende de a compra ter sido paga.** Se a compra ainda está em aberto no cartão, o valor volta ao `limite_usado` (e pode reativar o cartão — RN-020); se já foi paga (o dinheiro já saiu da conta), é creditado de volta na conta — evitando `limite_usado` negativo. O critério usa a não-negatividade do novo limite. Como o pagamento é sempre total e não há rastreio por compra individual, cenários mistos não são distinguidos — limitação conhecida e aceita nesta versão.

**Auditoria na camada de serviço, não via trigger.** Mantém a lógica centralizada em Python e testável, ao custo de chamar a auditoria explicitamente nos services. O registro de auditoria entra no **mesmo commit** da operação auditada (atomicidade). A tabela não possui `usuario_id` porque esta versão **não implementa autenticação/JWT** — forçar um responsável sem login seria incoerente; decisão consciente.

**Duas FKs para `conta_bancaria` na transferência** resolvidas com `foreign_keys` explícito em cada `relationship`, evitando ambiguidade no SQLAlchemy.

### Tratamento de concorrência (race conditions)

A atomicidade atual vem do commit único por operação. Sob concorrência real, dois saques simultâneos poderiam ler o mesmo saldo antes de qualquer commit. A evolução natural seria lock pessimista (`SELECT ... FOR UPDATE`) sobre a conta antes de calcular o novo saldo. Documentado como ponto de melhoria.

### Cenários de borda tratados

- **Entidade pai encerrada com filhos ativos** → RN-012 cancela os cartões no mesmo commit do encerramento.
- **Recurso limitado chega a zero** → compra que esgota o limite leva o cartão a `LIMITE_ATINGIDO` (RN-010); novas compras passam a ser rejeitadas (RN-004).
- **Modificar entidade em estado terminal** → rejeitado (cartão `CANCELADO`, conta `ENCERRADA`).
- **Cálculo derivado ficaria negativo** → o estorno de compra já paga credita na conta em vez de deixar o `limite_usado` negativo.

---

## 8. Tratamento de Erros

Os erros de negócio seguem um payload padronizado, conforme o item 5.3 do enunciado:

```json
{
  "error": "ACCOUNT_HAS_BALANCE",
  "message": "Conta bancária possui saldo restante.",
  "details": { "numero_conta": "1234567", "saldo_atual": "150.00" }
}
```

O mecanismo está em `app/core/exceptions.py`: uma exceção de domínio `BusinessError(code, message, details)` e um handler global registrado no `main.py` que a converte no envelope acima. Cada regra de negócio tem um código interno estável (ver coluna "Violação" de cada RN e a tabela de códigos em [`padronizacao_excecoes.md`](./padronizacao_excecoes.md)).

O guia completo — como registrar o handler, exemplos antes/depois e a serialização de `Decimal`/`Enum` no `details` — está em [`padronizacao_excecoes.md`](./padronizacao_excecoes.md).

---

## 9. Endpoints

### Usuários — `/usuarios`
| método | rota | descrição |
|---|---|---|
| POST | `/usuarios/` | cria um usuário |
| GET | `/usuarios/id/{id}` | busca por id |
| GET | `/usuarios/cpf/{cpf}` | busca por CPF |
| GET | `/usuarios/` | lista (paginação `limit`/`offset`) |

### Contas — `/contas`
| método | rota | descrição |
|---|---|---|
| POST | `/contas/` | cria conta (cpf + email) |
| GET | `/contas/id/{id}` | busca por id |
| GET | `/contas/numero_conta/{numero_conta}` | busca por número |
| GET | `/contas/usuario` | contas de um usuário (cpf + email) |
| GET | `/contas/` | lista (paginação) |
| PATCH | `/contas/numero_conta/{numero_conta}/encerrar` | encerra conta (RN-012, RN-016) |

### Cartões — `/cartoes`
| método | rota | descrição |
|---|---|---|
| POST | `/cartoes/` | cria cartão (RN-002) |
| GET | `/cartoes/id/{id}` | busca por id |
| GET | `/cartoes/numero/{numero_cartao}` | busca por número |
| GET | `/cartoes/conta/{numero_conta}` | cartões de uma conta |
| GET | `/cartoes/usuario` | cartões de um usuário |
| GET | `/cartoes/` | lista (paginação) |
| PATCH | `/cartoes/{numero_cartao}/bloquear` | bloqueia (transição validada) |
| PATCH | `/cartoes/{numero_cartao}/desbloquear` | desbloqueia (transição validada) |
| PATCH | `/cartoes/{numero_cartao}/cancelar` | cancela (RN-005, RN-019) |

### Transações — `/transacoes`
| método | rota | descrição |
|---|---|---|
| POST | `/transacoes/deposito` | depósito |
| POST | `/transacoes/saque` | saque |
| POST | `/transacoes/transferencia` | transferência |
| POST | `/transacoes/compra` | compra no cartão |
| POST | `/transacoes/pagamento-cartao` | pagamento do total usado |
| POST | `/transacoes/estorno` | estorno de compra concluída |
| GET | `/transacoes/id/{id}` | busca por id |
| GET | `/transacoes/usuario` | transações de um usuário |
| GET | `/transacoes/` | lista com **filtros** (`tipo`, `status`) + **paginação** |

O endpoint `GET /transacoes/` atende de uma vez aos requisitos de paginação e de filtros opcionais via query params, por exemplo:
```
GET /transacoes/?tipo=COMPRA_CARTAO&status=concluida&limit=10&offset=0
```

### Auditoria — `/auditoria`
| método | rota | descrição |
|---|---|---|
| GET | `/auditoria/` | lista com **filtros** (`tabela`, `ação`) + **paginação** |

---

## 10. Limitações Conhecidas

- **Sem autenticação/JWT** — a identidade do dono é verificada por cpf + email; a auditoria não registra o responsável.
- **Concorrência** — sem lock pessimista; adequado para uso single-writer, não para alta concorrência.
- **Estorno de cenários mistos** — múltiplas compras com pagamentos parciais não são distinguidas (ver decisões de design).
- **Testes automatizados** com pytest cobrindo os fluxos de cada regra de negócio são o próximo passo planejado.
