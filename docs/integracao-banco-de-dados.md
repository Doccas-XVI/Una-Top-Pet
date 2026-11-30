# Integração do sistema com o banco de dados

Este documento explica **como o UnaTopPet conversa com o banco de dados**: qual banco é usado, como a conexão é aberta, como o esquema evolui (migrações), como os dados são lidos e gravados, e quais garantias de integridade, auditoria e segurança existem.

> Para o desenho das tabelas e dos relacionamentos, veja o [DER (versão 4)](DER-v4.md). Este documento foca na **integração** entre o código Python/Flask e o SQLite.

---

## 1. Visão geral

| Item | Valor |
|------|-------|
| SGBD | **SQLite 3** (arquivo único, sem servidor) — requisito RNF01 |
| Driver | módulo `sqlite3` da biblioteca padrão do Python (sem ORM) |
| Arquivo do banco | `Database/clinica_veterinaria.db` |
| Variável para trocar o arquivo | `UNATOPPET_DB` (usada, por exemplo, pelos testes) |
| Versão atual do esquema | **4** (controlada por `PRAGMA user_version`) |
| Acesso ao banco | SQL escrito à mão, sempre com parâmetros (`?`) |

```mermaid
flowchart LR
    subgraph Clientes
        T["App do tutor<br/>static/tutor e static/web"]
        A["Área administrativa<br/>templates/admin"]
    end
    subgraph Flask["Flask (app.py)"]
        API["/api/... (JSON)"]
        ADM["/admin/... (HTML)"]
        R["regras.py<br/>validações"]
        E["entidades.py<br/>CRUD genérico"]
        S["seguranca.py<br/>limite de login"]
    end
    DBPY["db.py<br/>conexão, migração, log"]
    SQL[("SQLite<br/>clinica_veterinaria.db")]

    T --> API
    A --> ADM
    API --> R
    ADM --> R
    ADM --> E
    API --> S
    ADM --> S
    R --> DBPY
    E --> DBPY
    S --> DBPY
    API --> DBPY
    ADM --> DBPY
    DBPY --> SQL
```

### Arquivos envolvidos

| Arquivo | Papel na integração |
|---------|---------------------|
| [`db.py`](../db.py) | Abre a conexão, aplica migrações, grava o log de auditoria |
| [`app.py`](../app.py) | Rotas que executam SQL (`/admin/...` e `/api/...`) |
| [`entidades.py`](../entidades.py) | Descreve tabelas/colunas dos cadastros simples (gera o CRUD genérico) |
| [`regras.py`](../regras.py) | Validações que consultam o banco (agendamento) e relógio do sistema |
| [`seguranca.py`](../seguranca.py) | Limite de tentativas de login, usando a tabela de log |
| [`config.py`](../config.py) | Lê o `.env` (segredos; não afeta o caminho do banco) |
| `Database/*.sql` | Scripts de criação, carga inicial e migrações |
| `tools/` | Gera o DER a partir do banco real e carrega dados de demonstração |

---

## 2. Conexão com o banco

Definida em [`db.py`](../db.py).

```python
DB_PATH = os.environ.get("UNATOPPET_DB",
          os.path.join(BASE_DIR, "Database", "clinica_veterinaria.db"))

def conectar(caminho=None):
    con = sqlite3.connect(caminho or DB_PATH)
    con.row_factory = sqlite3.Row          # linhas acessíveis por nome: row["Nome"]
    con.execute("PRAGMA foreign_keys = ON")  # SQLite não ativa FKs por padrão!
    return con
```

Pontos importantes:

- **`PRAGMA foreign_keys = ON`** é executado em **toda** conexão. No SQLite as chaves estrangeiras vêm desligadas por padrão e a configuração vale só para a conexão atual; sem isso, as FKs do esquema não seriam verificadas.
- **`sqlite3.Row`** permite ler colunas por nome (`linha["Nome"]`) e converter facilmente para dicionário/JSON.
- Não há *connection pool*: o SQLite é um arquivo local e abrir uma conexão é barato.

### 2.1 Ciclo de vida: uma conexão por requisição

```python
def get_db():
    if "db" not in g:          # flask.g vive durante uma requisição
        g.db = conectar()
    return g.db

def fechar_db(_erro=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()
```

No `app.py`: `app.teardown_appcontext(banco.fechar_db)`. Assim:

1. A primeira chamada a `get_db()` numa requisição abre a conexão e a guarda em `flask.g`.
2. Todas as funções da mesma requisição reutilizam essa conexão.
3. Ao final da requisição (com sucesso ou erro) o Flask chama `fechar_db`, que fecha a conexão.

### 2.2 Transações

O módulo `sqlite3` abre uma transação implícita no primeiro `INSERT/UPDATE`. O código faz **commit explícito** depois de gravar e **rollback** quando o banco recusa a operação:

```python
try:
    cur = db.execute("INSERT INTO Agendamento (...) VALUES (?,?,?,?,?,?)", (...))
    registrar_log(db, "Agendamento", cur.lastrowid, "incluir", "...")  # mesma transação
    db.commit()
except sqlite3.IntegrityError as e:
    db.rollback()
    return erro_json(mensagem_integridade(e))
```

O registro de auditoria entra **na mesma transação** da alteração: ou grava os dois, ou nenhum.

---

## 3. Criação do banco e evolução do esquema (migrações)

### 3.1 Histórico de versões

| Versão | Origem | O que muda |
|--------|--------|-----------|
| 1 | `script_criacao_banco.sql` (original) | Tabelas base: Cliente, Profissional, Servico, Animal, Agendamento, Historico_saude, Anexo_midia |
| 2 | `script_migracao_v2.sql` | Agendamento ganha `ID_Cliente` (FK composta com o animal), Historico_saude ganha `ID_Agendamento` opcional, Anexo_midia pertence só ao histórico, índice único de horário do profissional |
| 3 | `script_migracao_v3.sql` | Coluna `Ativo` (exclusão lógica), `Senha_hash` em Cliente, e-mail único, status padronizados, tabelas `Profissional_Servico`, `Usuario_admin`, `Log_alteracao`, `Notificacao` |
| 4 | `script_migracao_v4.sql` | Tabela `Triagem_IA` (triagem veterinária assistida por IA) |

> O `script_criacao_banco.sql` atual já descreve o modelo da versão 2 (com `ID_Cliente` em Agendamento). O `script_migracao_v2.sql` serve para bancos criados com o script antigo e **não é executado automaticamente**; só as migrações v3 e v4 são automáticas.

### 3.2 Migração automática no start

Em `app.py`, logo após criar o `Flask`:

```python
banco.migrar()   # aplica as migrações pendentes (faz backup antes)
```

A função `db.migrar()`:

1. Lê a versão atual com `PRAGMA user_version`.
2. Se já estiver na `VERSAO_ESQUEMA` (4), **não faz nada** (idempotente) e devolve `False`.
3. Cria **cópia de segurança** antes de alterar (RNF05), se ainda não existir:
   - `clinica_veterinaria_backup_v2.db` quando o banco vem da versão 2;
   - `clinica_veterinaria_backup_v3.db` quando vem da versão 3.
4. Executa as etapas pendentes, **uma por vez**, e grava a nova versão:

```mermaid
flowchart TD
    A["python app.py"] --> B["banco.migrar()"]
    B --> C{"user_version >= 4?"}
    C -- Sim --> Z["Nada a fazer"]
    C -- Não --> D["Cria backup do estado atual"]
    D --> E{"user_version < 3?"}
    E -- Sim --> F["Executa script_migracao_v3.sql<br/>+ cria admin padrão<br/>+ define senha dos tutores existentes<br/>PRAGMA user_version = 3"]
    E -- Não --> G
    F --> G{"user_version < 4?"}
    G -- Sim --> H["Executa script_migracao_v4.sql<br/>PRAGMA user_version = 4"]
    G -- Não --> Z
    H --> Z
```

Detalhe: algumas cargas iniciais **não podem ser feitas em SQL puro** porque dependem de *hash* de senha. Por isso, após o script v3, o Python insere:

- o usuário administrador padrão (`admin` / `admin123`);
- a senha de demonstração (`123456`) para clientes que ainda não têm senha.

> [!WARNING]
> Essas credenciais são **apenas de demonstração**. Troque-as antes de qualquer uso real (a tela `/admin/conta` permite alterar a senha do administrador).

### 3.3 Criar um banco do zero

O banco versionado no repositório (`Database/clinica_veterinaria.db`) já está na versão 4. Para recriar manualmente a partir dos scripts, aplique na ordem:

```text
1. script_criacao_banco.sql      -- tabelas, índices e triggers (modelo v2)
2. script_insercao_registros.sql -- 20 registros de exemplo (opcional)
3. iniciar o sistema             -- migrar() aplica v3 e v4 sozinho
```

Dados adicionais de demonstração (opcional e repetível): `python tools/carregar_dados_demo.py`.

> [!NOTE]
> Embora o `.gitignore` liste `Database/*.db`, o arquivo `clinica_veterinaria.db` está versionado no Git. Depois de rodar a carga de demonstração ou usar o sistema localmente, **não faça commit do `.db`**.

---

## 4. Esquema: tabelas e responsabilidades

Estado atual do banco (versão 4):

| Tabela | Finalidade | Observações de integração |
|--------|-----------|---------------------------|
| `Cliente` | Tutores | CPF único; e-mail único (índice `uq_cliente_email`, case-insensitive); `Senha_hash` para login no app |
| `Animal` | Pets do tutor | FK → Cliente; índice único `(ID_animal, ID_cliente)` |
| `Profissional` | Veterinários e equipe | CRMV único |
| `Servico` | Catálogo de serviços | Nome único; `duracao_min` usado na agenda |
| `Profissional_Servico` | Serviços que cada profissional realiza (N:N) | Usada para validar o agendamento (RF03) |
| `Agendamento` | Serviço marcado para um animal | FK composta `(ID_Animal, ID_Cliente)`; índice único parcial de horário |
| `Historico_saude` | Prontuário do animal | Pode vincular-se a um agendamento |
| `Anexo_midia` | Referências (URLs) de exames/fotos | Pertence a um histórico |
| `Notificacao` | Aviso "pet pronto para buscar" | Lida/não lida no app do tutor |
| `Triagem_IA` | Triagens feitas pelo tutor + revisão da clínica | **A foto não é gravada**, só o indicador `Tem_Foto` |
| `Usuario_admin` | Usuários da área administrativa | Senha só como *hash* |
| `Log_alteracao` | Auditoria (RF11) e controle de tentativas de login | Ver seção 7 |

### 4.1 Convenções de dados

- **Datas/horas** são texto no formato `YYYY-MM-DD HH:MM:SS`, no **horário de Brasília**. O servidor pode estar em UTC (ex.: PythonAnywhere), então o código **nunca** usa `datetime.now()` direto: usa `regras.agora()` / `regras.agora_banco()`, e converte com `regras.para_banco()` / `regras.parse_datahora()`.
- **Booleanos** são inteiros `0/1` (`Ativo`, `Lida`, `Tem_Foto`).
- **Status do agendamento**: `Agendado | Realizado | Cancelado` (validado por trigger).
- **Triagem**: urgência em ASCII (`emergencia | prioritaria | rotina | nao_avaliada`) e `CHECK` no banco para `Urgencia_Final`, `Origem` e `Status`. Campos `Respostas` e `Resultado` guardam **JSON em texto**.

---

## 5. Como o código lê e grava dados

### 5.1 Consultas sempre parametrizadas

Valores vindos do usuário **nunca** são concatenados no SQL:

```python
db.execute("SELECT * FROM Animal WHERE ID_animal=? AND ID_cliente=? AND Ativo=1", (pet_id, cid))
```

### 5.2 CRUD genérico (`entidades.py` + `salvar_registro`)

Clientes, animais, profissionais e serviços usam o mesmo código, guiado pelo dicionário `ENTIDADES`. Cada entrada define tabela, chave primária, SELECT da listagem, colunas de busca, campos do formulário e **bloqueios** de exclusão.

```python
def salvar_registro(db, ent, valores, rid=None):
    cfg = ENTIDADES[ent]
    tabela, pk = cfg["tabela"], cfg["pk"]
    if rid:   # UPDATE
        antigo = db.execute(f"SELECT * FROM {tabela} WHERE {pk}=?", (rid,)).fetchone()
        sets = ", ".join(f"{c}=?" for c in valores)
        db.execute(f"UPDATE {tabela} SET {sets} WHERE {pk}=?", [*valores.values(), rid])
        registrar_log(db, tabela, rid, "alterar", diferencas(antigo, valores))
    else:     # INSERT
        ...
        registrar_log(db, tabela, rid, "incluir", ...)
```

> [!IMPORTANT]
> Nomes de **tabela e colunas** (que não podem ser parâmetros em SQL) vêm sempre de `entidades.py`, nunca do usuário. Os **valores** sempre vão como parâmetros `?`. Rotas com `<ent>` na URL validam a entidade com `cfg_ou_404`.

### 5.3 Exclusão lógica (inativar)

O banco **bloqueia `DELETE`** por trigger (veja a seção 6), então "excluir" no sistema significa `Ativo = 0`:

```python
def inativar_registro(db, ent, rid):
    for sql, motivo in cfg["bloqueios"]:               # ex.: cliente com animais ativos
        if db.execute(sql, (rid,)).fetchone()[0] > 0:
            return f"Não é possível excluir: este {cfg['singular']} {motivo}."
    db.execute(f"UPDATE {cfg['tabela']} SET Ativo=0 WHERE {cfg['pk']}=?", (rid,))
    registrar_log(db, cfg["tabela"], rid, "inativar", "exclusão lógica")
```

Registros inativados somem das listas, mas o histórico é preservado e pode ser **reativado**. Agendamentos não são excluídos: são **cancelados** (`status='Cancelado'`).

### 5.4 Exemplo completo: criar um agendamento (`POST /api/agendamentos`)

```mermaid
sequenceDiagram
    participant App as App do tutor
    participant API as Flask (app.py)
    participant Reg as regras.py
    participant DB as SQLite

    App->>API: POST /api/agendamentos (pet, serviço, profissional, data)
    API->>API: Confere sessão do tutor e cabeçalho X-Requested-With
    API->>Reg: validar_agendamento(...)
    Reg->>DB: SELECT Cliente, Animal, Profissional, Servico
    Reg->>DB: SELECT Profissional_Servico (habilitado?)
    Reg->>DB: SELECT agendamentos do dia (conflito de horário)
    Reg-->>API: lista de erros (vazia = ok)
    API->>DB: INSERT INTO Agendamento
    API->>DB: INSERT INTO Log_alteracao
    API->>DB: COMMIT
    DB-->>API: sucesso (ou IntegrityError -> ROLLBACK)
    API-->>App: {"ok": true, "id": ...}
```

A **validação em Python** dá mensagens amigáveis; o **banco** continua como última barreira (FK composta, índice único de horário, triggers de status). Se algo escapar da validação, o `sqlite3.IntegrityError` é capturado e traduzido por `mensagem_integridade()` (ex.: "Este profissional já tem um agendamento neste horário.").

### 5.5 Outros fluxos que gravam no banco

| Fluxo | Rota | Tabelas alteradas |
|-------|------|-------------------|
| Cadastro/edição de clientes, animais, profissionais, serviços | `/admin/<ent>/novo`, `/admin/<ent>/<id>/editar` | tabela da entidade, `Log_alteracao`; em profissionais, também `Profissional_Servico` |
| Agendar / cancelar / marcar realizado | `/admin/agendamentos/...`, `/api/agendamentos/...` | `Agendamento`, `Log_alteracao` |
| Avisar tutor que o pet está pronto | `POST /admin/agendamentos/<id>/notificar` | `Notificacao`, `Log_alteracao` |
| Marcar notificação como lida | `POST /api/notificacoes/<id>/lida` | `Notificacao` (`Lida=1`, filtrando por `ID_Cliente`) |
| Histórico de saúde e anexos | `/admin/historico/...` | `Historico_saude`, `Anexo_midia`, `Log_alteracao` |
| Triagem pelo tutor | `POST /api/triagem` | `Triagem_IA`, `Log_alteracao` |
| Revisão da triagem pela clínica | `/admin/triagens/<id>/revisar` | `Triagem_IA` (status, observação, revisor), `Log_alteracao` |
| Usuários admin e troca de senha | `/admin/usuarios`, `/admin/conta` | `Usuario_admin`, `Log_alteracao` |
| Login (admin e tutor) | `/admin/login`, `/api/login` | `Log_alteracao` (tentativas) |

### 5.6 Leitura agregada para o app do tutor

Quando o tutor entra, a rota `GET /api/dados` (`app.py`) devolve de uma vez um JSON com seus animais, serviços e profissionais ativos, habilitações (`Profissional_Servico`), agendamentos, histórico, notificações não lidas e a contagem de triagens do dia. Todas as consultas filtram pelo `ID_Cliente` da **sessão**, de modo que um tutor nunca vê dados de outro.

---

## 6. Garantias de integridade no próprio banco

As regras mais importantes ficam no banco, não só no Python, para que valham mesmo se alguém acessar o arquivo por outra ferramenta.

| Garantia | Mecanismo | Onde |
|----------|-----------|------|
| Vínculos válidos entre tabelas | `FOREIGN KEY ... ON DELETE RESTRICT ON UPDATE CASCADE` | todas as tabelas |
| O animal do agendamento pertence ao cliente do agendamento | FK composta `(ID_Animal, ID_Cliente)` → `Animal(ID_animal, ID_cliente)` | `Agendamento`, `Triagem_IA` |
| O histórico usa o mesmo animal do agendamento de origem | FK composta `(ID_Agendamento, ID_animal)` | `Historico_saude` |
| Sem dupla marcação do profissional | `UNIQUE INDEX (ID_Profissional, Data_Hora) WHERE status <> 'Cancelado'` | `Agendamento` |
| CPF, CRMV, nome de serviço, login únicos | `UNIQUE` | respectivas tabelas |
| E-mail do tutor único (sem diferenciar maiúsculas) | `UNIQUE INDEX uq_cliente_email ON Cliente(lower(Email)) WHERE Email IS NOT NULL` | `Cliente` |
| Status válido do agendamento | triggers `trg_agendamento_status_insert/update` | `Agendamento` |
| Valores válidos da triagem | `CHECK (...)` | `Triagem_IA` |
| **Sem exclusão física** (RNF02) | triggers `trg_block_delete_*` com `RAISE(ABORT, ...)` | Cliente, Profissional, Servico, Animal, Agendamento, Historico_saude, Anexo_midia, Triagem_IA |

> [!NOTE]
> As tabelas `Profissional_Servico`, `Notificacao`, `Usuario_admin` e `Log_alteracao` **não** têm trigger de bloqueio de `DELETE`. Na prática, o único `DELETE` do sistema é em `Profissional_Servico`, ao reescrever as habilitações de um profissional (apaga e reinsere dentro da mesma transação).

### Erros do banco traduzidos para o usuário

`mensagem_integridade()` mapeia o texto do `IntegrityError` para mensagens claras:

| Erro do SQLite contém | Mensagem mostrada |
|-----------------------|-------------------|
| `Cliente.CPF` | Já existe um registro com este CPF. |
| `uq_cliente_email` | Já existe um registro com este e-mail. |
| `Profissional.CRMV` | Já existe um registro com este CRMV. |
| `Servico.Nome_Servico` | Já existe um registro com este nome de serviço. |
| `Agendamento.Data_Hora` | Este profissional já tem um agendamento neste horário. |
| `FOREIGN KEY` | Vínculo inválido: confira cliente, animal, profissional e serviço. |

---

## 7. Auditoria e log de acessos (`Log_alteracao`)

### 7.1 Auditoria de alterações (RF11)

Toda inclusão, alteração, inativação, reativação, cancelamento etc. chama:

```python
registrar_log(db, tabela, id_registro, acao, detalhes)
```

que insere em `Log_alteracao` a data/hora (horário de Brasília), o **usuário responsável** e o detalhe da mudança. O usuário vem de `usuario_atual()`:

| Quem fez | Valor gravado em `Usuario` |
|----------|----------------------------|
| Administrador logado | `admin:<login>` |
| Tutor no aplicativo | `tutor:<id do cliente>` |
| Nenhum dos dois | `sistema` |

Em atualizações, `diferencas()` grava o "antes → depois" de cada campo alterado. O log pode ser consultado e pesquisado em `/admin/log` (últimas 300 linhas).

### 7.2 Limite de tentativas de login

Em [`seguranca.py`](../seguranca.py), as tentativas de login ficam **na própria tabela `Log_alteracao`** (`Tabela='Login'`, `Acao='login_ok'` ou `'login_falha'`, `Detalhes='canal:identificador'`). Regra: **5 falhas** para o mesmo login/e-mail em **10 minutos** bloqueiam novas tentativas; um login correto zera a contagem. Como está no banco, o bloqueio sobrevive a reinicializações do servidor. A senha **nunca** é gravada.

---

## 8. Segurança na integração

| Cuidado | Como é feito |
|---------|--------------|
| Injeção de SQL | Parâmetros `?` em todas as consultas; nomes de tabela/coluna só de `entidades.py` |
| Senhas | Apenas `Senha_hash` (`werkzeug.security`); nunca texto puro |
| Isolamento entre tutores | Consultas da API filtram por `session["cliente_id"]` |
| Acesso administrativo | `before_request` exige admin logado e confere no banco se o usuário continua ativo (`Usuario_admin.Ativo=1`) |
| CSRF | Formulários `/admin` levam `_csrf`; a API exige o cabeçalho `X-Requested-With: fetch` |
| Dados sensíveis da triagem | A foto da triagem **não** é gravada; só `Tem_Foto` |
| Segredos | `.env` fora do Git (`SECRET_KEY`, `GEMINI_API_KEY`) |
| Arquivo do banco | Contém dados pessoais (CPF, telefone, endereço): proteja e não publique |

---

## 9. Backup e recuperação (RNF05)

| Tipo | Como funciona |
|------|---------------|
| **Antes de migrar** | `db.migrar()` copia o banco para `clinica_veterinaria_backup_v2.db` ou `..._v3.db` antes de alterar o esquema |
| **Sob demanda (admin)** | `/admin/backup` usa a API de backup do SQLite (`db.backup(destino)`), que gera uma **cópia consistente** mesmo com o banco em uso. O download se chama `clinica_veterinaria_backup_AAAAMMDD_HHMMSS.db` e a ação é registrada no log |

Para restaurar, pare o sistema e substitua `Database/clinica_veterinaria.db` pelo arquivo de backup. A versão do esquema (`user_version`) viaja junto com o arquivo; ao iniciar, o `migrar()` aplica apenas as etapas que faltarem.

---

## 10. Testes e ferramentas

Os testes **não alteram o banco real**: copiam o `.db` para uma pasta temporária e apontam `UNATOPPET_DB` para essa cópia (também definem `UNATOPPET_SEM_ENV=1` para nunca usar chaves reais).

```bash
python tests/test_crud.py        # migração, CRUD, regras de agenda, API do tutor
python tests/test_correcoes.py   # fuso, conta/usuários, limite de login, DER, dados demo
python tests/test_triagem.py     # triagem: regras, IA simulada, privacidade, limites, revisão
```

Ferramentas em `tools/`:

| Comando | Função |
|---------|--------|
| `python tools/gerar_der_mermaid.py --salvar` | Lê o banco real e regenera `docs/DER-v<versão>.md` |
| `python tools/carregar_dados_demo.py` | Carrega dados fictícios (idempotente). **Altera o `.db`** |

---

## 11. Implantação (ex.: PythonAnywhere)

- O banco é um arquivo: o servidor precisa de **permissão de escrita** em `Database/` (e na pasta, para criar backups e arquivos temporários do SQLite).
- Para usar outro local, defina `UNATOPPET_DB` no ambiente (ex.: no arquivo WSGI).
- Na primeira execução da nova versão, a migração roda sozinha e gera o backup (veja [publicacao-pythonanywhere.md](publicacao-pythonanywhere.md)).
- O fuso horário do servidor não importa: todas as datas gravadas passam por `regras.agora()` (Brasília).

---

## 12. Limitações e pontos de atenção

- **SQLite é um arquivo com um escritor por vez.** Atende bem a uma clínica pequena; se houver muitos acessos simultâneos de escrita, considere migrar para um SGBD de servidor (PostgreSQL/MySQL). O código usa SQL padrão com poucos recursos específicos (`PRAGMA`, `group_concat`, `date()`, `datetime('now','localtime')`).
- **Sem ORM:** o esquema é mantido por scripts SQL. Ao criar uma nova alteração, crie `script_migracao_v5.sql`, incremente `VERSAO_ESQUEMA` em `db.py`, adicione a etapa em `migrar()` e regenere o DER.
- **Migração v2 é manual**; só v3 e v4 são automáticas.
- **Credenciais de demonstração** (`admin/admin123`, tutores `123456`) devem ser trocadas em produção.
- **CPF** é validado apenas pelos 11 dígitos (sem dígito verificador), pois os CPFs de exemplo não passariam na validação completa.
- **Anexos** guardam só a referência (URL/caminho) no banco, não o arquivo em si.

---

## 13. Como adicionar uma nova mudança no banco (resumo)

1. Escreva `Database/script_migracao_vN.sql` (idempotente quando possível: `IF NOT EXISTS`) dentro de `BEGIN TRANSACTION ... COMMIT`.
2. Em `db.py`: adicione a constante do caminho do script, aumente `VERSAO_ESQUEMA` e inclua o bloco `if versao < N:` em `migrar()`, terminando com `PRAGMA user_version = N`.
3. Chame `registrar_log(...)` em toda rota nova que grave dados.
4. Use apenas consultas parametrizadas.
5. Ajuste `entidades.py` se for um cadastro simples.
6. Rode os testes e regenere o DER (`python tools/gerar_der_mermaid.py --salvar`).
