# Consultas SQL utilizadas no sistema

Catálogo das instruções SQL que o UnaTopPet executa: **onde** estão no código, **o que fazem** e **com quais parâmetros**. Complementa o [guia de integração com o banco](integracao-banco-de-dados.md) e o [DER](DER-v4.md).

> [!NOTE]
> Todas as consultas rodam em SQLite, via módulo `sqlite3`, **sempre com parâmetros `?`** para valores. Nomes de tabela e coluna só são montados dinamicamente a partir de [`entidades.py`](../entidades.py) (nunca de dados do usuário). Referências a arquivos: `app.py` = [app.py](../app.py), `regras.py` = [regras.py](../regras.py), `seguranca.py` = [seguranca.py](../seguranca.py), `db.py` = [db.py](../db.py).

## Sumário

1. [Resumo por tipo de operação](#1-resumo-por-tipo-de-operação)
2. [Autenticação e segurança](#2-autenticação-e-segurança)
3. [Painel administrativo](#3-painel-administrativo)
4. [Cadastros genéricos (clientes, animais, profissionais, serviços)](#4-cadastros-genéricos)
5. [Agendamentos](#5-agendamentos)
6. [Notificações](#6-notificações)
7. [Histórico de saúde e anexos](#7-histórico-de-saúde-e-anexos)
8. [Triagem com IA](#8-triagem-com-ia)
9. [API do aplicativo do tutor](#9-api-do-aplicativo-do-tutor)
10. [Auditoria (log)](#10-auditoria-log)
11. [Migrações e inicialização](#11-migrações-e-inicialização)
12. [Backup](#12-backup)
13. [Scripts e ferramentas](#13-scripts-e-ferramentas)
14. [Padrões e técnicas SQL usadas](#14-padrões-e-técnicas-sql-usadas)
15. [Observações sobre desempenho](#15-observações-sobre-desempenho)

---

## 1. Resumo por tipo de operação

| Operação | Onde é usada | Observação |
|----------|--------------|------------|
| `SELECT` simples por chave | Praticamente todas as rotas | `WHERE pk=?` |
| `SELECT` com `JOIN` | Listas de agendamentos, histórico, triagens, notificações, API do tutor | Até 4 tabelas |
| `SELECT COUNT(*)` | Painel, regras de bloqueio, limites da triagem, login | Indicadores e validações |
| `INSERT` | Cadastros, agendamento, histórico, anexo, notificação, triagem, log | Sempre com log na mesma transação |
| `UPDATE` | Edição, inativar/reativar (`Ativo`), status do agendamento, senhas, revisão de triagem, leitura de notificação | Nunca altera a chave primária |
| `DELETE` | **Somente** `Profissional_Servico` (reescrita das habilitações) | O banco bloqueia `DELETE` nas demais tabelas por trigger |
| `PRAGMA` | Conexão, migração, backup, geração do DER | `foreign_keys`, `user_version`, `table_info`, `foreign_key_list` |
| DDL (`CREATE`, `ALTER`) | Só nos scripts `Database/*.sql` | Executados por `db.migrar()` ou manualmente |

---

## 2. Autenticação e segurança

### 2.1 Login do administrador — `app.py` (`admin_login`)

```sql
SELECT * FROM Usuario_admin WHERE Login=? AND Ativo=1
```
Busca o usuário ativo; a senha é conferida em Python (`check_password_hash`).

### 2.2 Login do tutor — `app.py` (`api_login`)

```sql
SELECT * FROM Cliente WHERE lower(Email)=? AND Ativo=1
```
Usa o índice único `uq_cliente_email` (`lower(Email)`), por isso o e-mail não diferencia maiúsculas.

### 2.3 Revalidação do admin a cada requisição — `app.py` (`protecoes`)

```sql
SELECT 1 FROM Usuario_admin WHERE ID_Usuario=? AND Ativo=1
```
Se o usuário foi inativado enquanto estava logado, perde o acesso imediatamente.

### 2.4 Limite de tentativas de login — `seguranca.py`

As tentativas ficam em `Log_alteracao` (`Tabela='Login'`).

```sql
-- último login correto do identificador
SELECT COALESCE(MAX(ID_Log), 0) FROM Log_alteracao
 WHERE Tabela='Login' AND Acao='login_ok' AND Detalhes=?;

-- falhas na janela de 10 min, depois do último sucesso (bloqueia se >= 5)
SELECT COUNT(*) FROM Log_alteracao
 WHERE Tabela='Login' AND Acao='login_falha'
   AND Detalhes=? AND Data_Hora>=? AND ID_Log>?;

-- registrar o resultado (a senha nunca é gravada)
INSERT INTO Log_alteracao (Data_Hora, Usuario, Tabela, ID_Registro, Acao, Detalhes)
VALUES (?, 'anonimo', 'Login', NULL, ?, ?);
```
`Detalhes` guarda a chave `canal:identificador` (ex.: `tutor:ana@email.com`).

### 2.5 Cadastro de usuários e troca de senha — `app.py`

```sql
SELECT * FROM Usuario_admin WHERE ID_Usuario=?                              -- /admin/conta e edição
UPDATE Usuario_admin SET Senha_hash=? WHERE ID_Usuario=?                    -- troca/redefinição de senha
UPDATE Usuario_admin SET Nome=? WHERE ID_Usuario=?                          -- edição
INSERT INTO Usuario_admin (Nome, Login, Senha_hash) VALUES (?,?,?)          -- novo usuário (Login é UNIQUE)
SELECT ID_Usuario, Nome, Login, Ativo FROM Usuario_admin ORDER BY Ativo DESC, Nome   -- listagem
SELECT 1 FROM Usuario_admin WHERE ID_Usuario=?                              -- existência
SELECT COUNT(*) FROM Usuario_admin WHERE Ativo=1 AND ID_Usuario<>?          -- impede inativar o último admin
UPDATE Usuario_admin SET Ativo=0 WHERE ID_Usuario=?                         -- inativar
UPDATE Usuario_admin SET Ativo=1 WHERE ID_Usuario=?                         -- reativar
```

---

## 3. Painel administrativo

`app.py` (`admin_painel`). Indicadores com `COUNT(*)`:

```sql
SELECT COUNT(*) FROM Cliente      WHERE Ativo=1;
SELECT COUNT(*) FROM Animal       WHERE Ativo=1;
SELECT COUNT(*) FROM Profissional WHERE Ativo=1;
SELECT COUNT(*) FROM Servico      WHERE Ativo=1;
SELECT COUNT(*) FROM Agendamento  WHERE status='Agendado';
SELECT COUNT(*) FROM Agendamento  WHERE date(Data_Hora)=? AND status<>'Cancelado';   -- hoje
SELECT COUNT(*) FROM Triagem_IA   WHERE Status='Pendente';
SELECT COUNT(*) FROM Triagem_IA   WHERE Status='Pendente' AND Urgencia_Final='emergencia';
```

Listas (reutilizam a consulta-base `SQL_AGENDAMENTO`, seção 5.1):

```sql
-- próximos 6 agendamentos
<SQL_AGENDAMENTO> WHERE ag.status='Agendado' AND ag.Data_Hora >= ? ORDER BY ag.Data_Hora LIMIT 6

-- atrasados (ainda "Agendado" com data no passado)
<SQL_AGENDAMENTO> WHERE ag.status='Agendado' AND ag.Data_Hora <  ? ORDER BY ag.Data_Hora
```

Alerta de senha padrão:

```sql
SELECT Senha_hash FROM Usuario_admin WHERE ID_Usuario=?
```

---

## 4. Cadastros genéricos

Clientes, animais, profissionais e serviços compartilham o mesmo código ([`entidades.py`](../entidades.py) + `app.py`). Abaixo, a forma geral e a configuração de cada entidade.

### 4.1 Listagem com busca e filtro de inativos — `admin_lista`

Montada dinamicamente:

```sql
<lista_sql da entidade>
WHERE <alias>.Ativo=1                                  -- omitido se "mostrar inativos"
  AND (<col1> LIKE ? OR <col2> LIKE ? OR ...)          -- busca; parâmetro = %texto%
ORDER BY <alias>.Ativo DESC, <ordem da entidade>
```

`lista_sql` e colunas de busca por entidade:

| Entidade | `lista_sql` | Busca (`LIKE`) | Ordem |
|----------|-------------|----------------|-------|
| clientes | `SELECT c.* FROM Cliente c` | Nome, CPF, Telefone, Email | `c.Nome` |
| animais | `SELECT a.*, c.Nome AS tutor FROM Animal a JOIN Cliente c ON c.ID_Cliente = a.ID_cliente` | nome, raça, espécie, nome do tutor | `a.nome` |
| profissionais | `SELECT p.*, (subconsulta group_concat) AS servicos FROM Profissional p` | Nome, CRMV, Especialidade | `p.Nome` |
| servicos | `SELECT s.* FROM Servico s` | Nome_Servico, Categoria, Descricao | `s.Nome_Servico` |

A listagem de profissionais usa uma **subconsulta correlacionada** para mostrar os serviços habilitados:

```sql
SELECT p.*,
       (SELECT group_concat(s.Nome_Servico, ', ')
          FROM Profissional_Servico ps
          JOIN Servico s ON s.Id_servico = ps.ID_Servico
         WHERE ps.ID_Profissional = p.ID_Profissional) AS servicos
  FROM Profissional p
```

### 4.2 Leitura de um registro — `registro_ou_404`, `salvar_registro`

```sql
SELECT * FROM <tabela> WHERE <pk>=?
```

### 4.3 Inclusão e alteração — `salvar_registro`

```sql
INSERT INTO <tabela> (<colunas>) VALUES (?, ?, ...)
UPDATE <tabela> SET <col1>=?, <col2>=?, ... WHERE <pk>=?
```
As colunas vêm do dicionário validado em `regras.validar_campos`. Após o `UPDATE`, `diferencas()` monta o texto "antes → depois" que vai para o log.

### 4.4 Validação de chave estrangeira no formulário — `admin_form`

```sql
SELECT Ativo FROM <tabela_alvo> WHERE <pk_alvo>=?
```
Garante que o vínculo (ex.: tutor do animal) exista e esteja ativo. As opções do `<select>` vêm de `FK_OPCOES`:

```sql
SELECT ID_Cliente AS id,
       Nome || CASE WHEN Ativo=0 THEN ' (inativo)' ELSE '' END AS rotulo
  FROM Cliente
 ORDER BY Ativo DESC, Nome
```

### 4.5 Senha do tutor definida pelo admin — `admin_form`

```sql
UPDATE Cliente SET Senha_hash=? WHERE ID_Cliente=?
```

### 4.6 Serviços habilitados do profissional (N:N) — `admin_form`

```sql
SELECT * FROM Servico WHERE Ativo=1 ORDER BY Nome_Servico;                    -- checkboxes
SELECT ID_Servico FROM Profissional_Servico WHERE ID_Profissional=?;          -- já habilitados

-- ao salvar: reescreve as habilitações (único DELETE do sistema)
DELETE FROM Profissional_Servico WHERE ID_Profissional=?;
INSERT INTO Profissional_Servico VALUES (?,?);                                -- executemany
```

### 4.7 Inativação (exclusão lógica) — `inativar_registro`

Primeiro, as consultas de **bloqueio** de `entidades.py` (se algum `COUNT` > 0, não inativa):

| Entidade | Consulta de bloqueio | Motivo exibido |
|----------|---------------------|----------------|
| clientes | `SELECT COUNT(*) FROM Animal WHERE ID_cliente=? AND Ativo=1` | possui animais ativos |
| clientes | `SELECT COUNT(*) FROM Agendamento WHERE ID_Cliente=? AND status='Agendado'` | possui agendamentos em aberto |
| animais | `SELECT COUNT(*) FROM Agendamento WHERE ID_Animal=? AND status='Agendado'` | possui agendamentos em aberto |
| profissionais | `SELECT COUNT(*) FROM Agendamento WHERE ID_Profissional=? AND status='Agendado'` | possui agendamentos em aberto |
| servicos | `SELECT COUNT(*) FROM Agendamento WHERE ID_Servico=? AND status='Agendado'` | possui agendamentos em aberto |

Depois:

```sql
UPDATE <tabela> SET Ativo=0 WHERE <pk>=?
```

### 4.8 Reativação — `admin_reativar`

```sql
SELECT Ativo FROM Cliente WHERE ID_Cliente=?          -- animal: o tutor precisa estar ativo
UPDATE <tabela> SET Ativo=1 WHERE <pk>=?
```

---

## 5. Agendamentos

### 5.1 Consulta-base `SQL_AGENDAMENTO` — `app.py`

Usada na listagem, no painel e nas ações de cancelar/realizado/notificar:

```sql
SELECT ag.*, c.Nome AS cliente, c.Telefone AS cliente_tel, an.nome AS animal,
       p.Nome AS profissional, s.Nome_Servico AS servico, s.Preco AS preco, s.duracao_min,
       (SELECT MAX(Data_Envio) FROM Notificacao n
         WHERE n.ID_Agendamento = ag.ID_Agendamento) AS ultima_notif
  FROM Agendamento ag
  JOIN Cliente c      ON c.ID_Cliente      = ag.ID_Cliente
  JOIN Animal an      ON an.ID_animal      = ag.ID_Animal
  JOIN Profissional p ON p.ID_Profissional = ag.ID_Profissional
  JOIN Servico s      ON s.Id_servico      = ag.ID_Servico
```

### 5.2 Listagem com filtros — `admin_agendamentos`

Cláusulas `WHERE` acrescentadas conforme os filtros preenchidos (todas parametrizadas):

```sql
<SQL_AGENDAMENTO>
WHERE date(ag.Data_Hora)=?          -- filtro por data
  AND ag.ID_Profissional=?          -- por profissional
  AND c.Nome LIKE ?                 -- por cliente (%texto%)
  AND ag.status=?                   -- Agendado | Realizado | Cancelado
ORDER BY ag.Data_Hora DESC
```

```sql
SELECT ID_Profissional, Nome FROM Profissional ORDER BY Nome       -- opções do filtro
```

### 5.3 Formulário (novo / reagendar) — `admin_agendamento_form`

```sql
SELECT * FROM Agendamento WHERE ID_Agendamento=?                    -- carregar para edição

SELECT ID_Cliente, Nome FROM Cliente WHERE Ativo=1 ORDER BY Nome
SELECT ID_animal, ID_cliente, nome, especie FROM Animal WHERE Ativo=1 ORDER BY nome
SELECT Id_servico, Nome_Servico, duracao_min, Preco FROM Servico WHERE Ativo=1 ORDER BY Nome_Servico
SELECT p.ID_Profissional, p.Nome, p.Especialidade,
       (SELECT group_concat(ID_Servico) FROM Profissional_Servico ps
         WHERE ps.ID_Profissional=p.ID_Profissional) AS servicos
  FROM Profissional p WHERE p.Ativo=1 ORDER BY p.Nome
```

Gravação:

```sql
INSERT INTO Agendamento (Data_Hora, status, ID_Servico, ID_Cliente, ID_Animal, ID_Profissional)
VALUES (?, 'Agendado', ?, ?, ?, ?);

UPDATE Agendamento SET Data_Hora=?, ID_Cliente=?, ID_Animal=?, ID_Servico=?, ID_Profissional=?
 WHERE ID_Agendamento=?;                                           -- reagendar
```

### 5.4 Regras de agendamento — `regras.validar_agendamento`

Antes de gravar (admin **e** API do tutor), são feitas estas leituras:

```sql
SELECT * FROM Cliente      WHERE ID_Cliente=?;       -- existe e está ativo?
SELECT * FROM Animal       WHERE ID_animal=?;        -- existe, ativo e do cliente?
SELECT * FROM Profissional WHERE ID_Profissional=?;  -- existe e está ativo?
SELECT * FROM Servico      WHERE Id_servico=?;       -- existe e está ativo? (duração)

-- profissional habilitado a realizar o serviço?
SELECT 1 FROM Profissional_Servico WHERE ID_Profissional=? AND ID_Servico=?;

-- conflito de horário: agendamentos ativos do profissional no dia
SELECT a.ID_Agendamento, a.Data_Hora, s.duracao_min
  FROM Agendamento a JOIN Servico s ON s.Id_servico = a.ID_Servico
 WHERE a.ID_Profissional = ? AND a.status <> 'Cancelado'
   AND date(a.Data_Hora) = date(?);
```

A **sobreposição** de intervalos (`início < fim_outro AND início_outro < fim`) é calculada em Python usando `duracao_min`. O banco ainda tem o índice único `uq_agendamento_profissional_horario` como última barreira contra horários idênticos.

### 5.5 Mudança de status — `app.py`

```sql
UPDATE Agendamento SET status='Cancelado' WHERE ID_Agendamento=?   -- admin e tutor (API)
UPDATE Agendamento SET status='Realizado' WHERE ID_Agendamento=?   -- admin, ou ao registrar atendimento no histórico
SELECT * FROM Agendamento WHERE ID_Agendamento=? AND ID_Cliente=?  -- API: o agendamento é do tutor logado?
```

---

## 6. Notificações

```sql
-- admin avisa o tutor (pet pronto para buscar) — app.py: admin_agendamento_notificar
INSERT INTO Notificacao (ID_Agendamento, ID_Cliente, Canal, Mensagem, Data_Envio)
VALUES (?, ?, 'app', ?, ?);

-- tela /admin/notificacoes (últimas 200)
SELECT n.*, c.Nome AS cliente, an.nome AS animal
  FROM Notificacao n
  JOIN Cliente c      ON c.ID_Cliente      = n.ID_Cliente
  JOIN Agendamento ag ON ag.ID_Agendamento = n.ID_Agendamento
  JOIN Animal an      ON an.ID_animal      = ag.ID_Animal
 ORDER BY n.ID_Notificacao DESC LIMIT 200;

-- app do tutor: notificações não lidas (em /api/dados)
SELECT * FROM Notificacao WHERE ID_Cliente=? AND Lida=0 ORDER BY ID_Notificacao DESC;

-- tutor marca como lida (filtra pelo dono, evita mexer na de outro tutor)
UPDATE Notificacao SET Lida=1 WHERE ID_Notificacao=? AND ID_Cliente=?;
```

---

## 7. Histórico de saúde e anexos

### 7.1 Consulta-base `SQL_HISTORICO`

```sql
SELECT h.*, an.nome AS animal, c.Nome AS tutor, p.Nome AS profissional
  FROM Historico_saude h
  JOIN Animal an      ON an.ID_animal      = h.ID_animal
  JOIN Cliente c      ON c.ID_Cliente      = an.ID_cliente
  JOIN Profissional p ON p.ID_Profissional = h.ID_Profissional
```

### 7.2 Listagem — `admin_historico`

```sql
<SQL_HISTORICO>
WHERE h.Ativo=1                                                           -- omitido se "mostrar inativos"
  AND h.ID_animal=?                                                       -- filtro por animal
  AND (h.descricao LIKE ? OR h.tipo_registro LIKE ? OR an.nome LIKE ? OR c.Nome LIKE ?)
ORDER BY h.data_registro DESC;

SELECT * FROM Anexo_midia ORDER BY Id_anexo;                              -- agrupados por histórico em Python
SELECT a.*, c.Nome AS tutor FROM Animal a JOIN Cliente c ON c.ID_Cliente=a.ID_cliente WHERE a.ID_animal=?;
SELECT ID_animal, nome FROM Animal ORDER BY nome;                         -- filtro
```

### 7.3 Formulário e gravação — `admin_historico_form`

```sql
SELECT * FROM Historico_saude WHERE ID_historico=?;                       -- edição
SELECT * FROM Agendamento WHERE ID_Agendamento=?;                         -- vínculo opcional com atendimento
SELECT 1 FROM Animal WHERE ID_animal=? AND Ativo=1;                       -- animal ativo?
SELECT 1 FROM Profissional WHERE ID_Profissional=? AND Ativo=1;           -- profissional ativo?

INSERT INTO Historico_saude (ID_animal, ID_Profissional, ID_Agendamento, data_registro, tipo_registro, descricao)
VALUES (?,?,?,?,?,?);

UPDATE Historico_saude SET ID_animal=?, ID_Profissional=?, data_registro=?, tipo_registro=?, descricao=?
 WHERE ID_historico=?;

-- RF09: registrar o atendimento conclui o agendamento
UPDATE Agendamento SET status='Realizado' WHERE ID_Agendamento=?;

INSERT INTO Anexo_midia (id_historico, url_midia, tipo_midia) VALUES (?,?,?);
```

Listas de apoio do formulário:

```sql
SELECT ag.ID_Agendamento, ag.ID_Animal, ag.ID_Profissional, ag.Data_Hora, ag.status,
       an.nome AS animal, s.Nome_Servico AS servico
  FROM Agendamento ag
  JOIN Animal an  ON an.ID_animal = ag.ID_Animal
  JOIN Servico s  ON s.Id_servico = ag.ID_Servico
 WHERE ag.status <> 'Cancelado' ORDER BY ag.Data_Hora DESC LIMIT 150;

SELECT a.ID_animal, a.nome, c.Nome AS tutor
  FROM Animal a JOIN Cliente c ON c.ID_Cliente=a.ID_cliente WHERE a.Ativo=1 ORDER BY a.nome;

SELECT ID_Profissional, Nome FROM Profissional WHERE Ativo=1 ORDER BY Nome;
SELECT * FROM Anexo_midia WHERE id_historico=?;                           -- anexos do registro em edição
```

### 7.4 Inativar / reativar

```sql
SELECT * FROM Historico_saude WHERE ID_historico=?;
UPDATE Historico_saude SET Ativo=0 WHERE ID_historico=?;
UPDATE Historico_saude SET Ativo=1 WHERE ID_historico=?;
```

---

## 8. Triagem com IA

### 8.1 Gravação pelo tutor — `api_triagem`

```sql
INSERT INTO Triagem_IA (ID_Animal, ID_Cliente, Data_Hora, Sintomas, Duracao, Respostas, Tem_Foto,
                        Urgencia_Regra, Urgencia_IA, Urgencia_Final, Resultado, Origem)
VALUES (?,?,?,?,?,?,?,?,?,?,?,?);
```
`Respostas` e `Resultado` são JSON em texto; `Status` entra com o padrão `'Pendente'`; a foto **não** é gravada (só `Tem_Foto`).

### 8.2 Limites e dados de apoio

```sql
-- animal pertence ao tutor logado? (pet_do_tutor)
SELECT * FROM Animal WHERE ID_animal=? AND ID_cliente=? AND Ativo=1;

-- limite diário por tutor (padrão 5)
SELECT COUNT(*) FROM Triagem_IA WHERE ID_Cliente=? AND date(Data_Hora)=?;

-- limite global diário de chamadas à IA (padrão 60)
SELECT COUNT(*) FROM Triagem_IA WHERE Origem='gemini' AND date(Data_Hora)=?;

-- nome do tutor (só para anonimizar o texto enviado à IA)
SELECT Nome FROM Cliente WHERE ID_Cliente=?;
```

### 8.3 Histórico do tutor — `triagens_do_tutor`

```sql
SELECT t.*, an.nome AS pet_nome
  FROM Triagem_IA t JOIN Animal an ON an.ID_animal = t.ID_Animal
 WHERE t.ID_Cliente=? ORDER BY t.ID_Triagem DESC LIMIT ?;
```

### 8.4 Revisão pela clínica — `admin_triagens`, `admin_triagem_detalhe`, `admin_triagem_revisar`

Listagem com filtros e **ordenação por prioridade** (pendentes primeiro, depois urgência, depois mais recentes):

```sql
SELECT t.*, an.nome AS animal, c.Nome AS tutor
  FROM Triagem_IA t
  JOIN Animal an  ON an.ID_animal = t.ID_Animal
  JOIN Cliente c  ON c.ID_Cliente = t.ID_Cliente
 WHERE t.Urgencia_Final=?            -- filtros opcionais
   AND t.Status=?
   AND t.ID_Animal=?
   AND date(t.Data_Hora)=?
 ORDER BY (t.Status='Pendente') DESC,
          CASE t.Urgencia_Final WHEN 'emergencia' THEN 3
                                WHEN 'prioritaria' THEN 2
                                WHEN 'rotina'      THEN 1 ELSE 0 END DESC,
          t.ID_Triagem DESC
 LIMIT 300;
```

Detalhe:

```sql
SELECT t.*, an.nome AS animal, an.especie, an.raca, an.porte, an.data_nascimento,
       c.Nome AS tutor, c.Telefone AS tutor_tel
  FROM Triagem_IA t
  JOIN Animal an ON an.ID_animal = t.ID_Animal
  JOIN Cliente c ON c.ID_Cliente = t.ID_Cliente
 WHERE t.ID_Triagem=?;
```

Revisão:

```sql
SELECT 1 FROM Triagem_IA WHERE ID_Triagem=?;
UPDATE Triagem_IA
   SET Status='Revisada', Observacao_Clinica=?, Revisada_Por=?, Revisada_Em=?
 WHERE ID_Triagem=?;
```

---

## 9. API do aplicativo do tutor

### 9.1 Carga completa — `GET /api/dados` (`api_dados`)

Todas as consultas filtram pelo `ID_Cliente` da **sessão**.

```sql
SELECT * FROM Cliente WHERE ID_Cliente=?;                                  -- dados e status do tutor
SELECT * FROM Profissional_Servico;                                        -- habilitações (mapa em Python)
SELECT * FROM Anexo_midia ORDER BY Id_anexo;                               -- mapeados por histórico em Python

SELECT * FROM Animal WHERE ID_cliente=? AND Ativo=1 ORDER BY ID_animal;    -- pets do tutor
SELECT * FROM Servico WHERE Ativo=1 ORDER BY Nome_Servico;                 -- catálogo
SELECT * FROM Profissional WHERE Ativo=1 ORDER BY Nome;                    -- profissionais

-- agendamentos do tutor
SELECT ag.*, an.nome AS animal, an.especie, s.Nome_Servico AS servico, s.Preco AS preco,
       p.Nome AS profissional, p.Especialidade
  FROM Agendamento ag
  JOIN Animal an      ON an.ID_animal      = ag.ID_Animal
  JOIN Servico s      ON s.Id_servico      = ag.ID_Servico
  JOIN Profissional p ON p.ID_Profissional = ag.ID_Profissional
 WHERE ag.ID_Cliente=? ORDER BY ag.Data_Hora;

-- histórico de saúde dos pets do tutor
SELECT h.*, p.Nome AS profissional
  FROM Historico_saude h
  JOIN Animal an      ON an.ID_animal      = h.ID_animal
  JOIN Profissional p ON p.ID_Profissional = h.ID_Profissional
 WHERE an.ID_cliente=? AND h.Ativo=1 ORDER BY h.data_registro DESC;

SELECT * FROM Notificacao WHERE ID_Cliente=? AND Lida=0 ORDER BY ID_Notificacao DESC;
SELECT COUNT(*) FROM Triagem_IA WHERE ID_Cliente=? AND date(Data_Hora)=?;  -- triagens feitas hoje
-- + triagens_do_tutor (seção 8.3)
```

### 9.2 Cadastro do tutor — `POST /api/cadastro`

```sql
INSERT INTO Cliente (Nome, CPF, Telefone, Email, Endereco) VALUES (?,?,?,?,?);   -- via salvar_registro
UPDATE Cliente SET Senha_hash=? WHERE ID_Cliente=?;
```
Violações de `UNIQUE` (CPF, e-mail) viram mensagem amigável (`mensagem_integridade`).

### 9.3 Pets — `POST/PUT/DELETE /api/pets`

Reutilizam o CRUD genérico (seções 4.3 e 4.7) e a conferência de dono:

```sql
SELECT * FROM Animal WHERE ID_animal=? AND ID_cliente=? AND Ativo=1;
INSERT INTO Animal (ID_cliente, nome, especie, raca, data_nascimento, sexo, porte) VALUES (?,?,?,?,?,?,?);
UPDATE Animal SET ... WHERE ID_animal=?;
UPDATE Animal SET Ativo=0 WHERE ID_animal=?;       -- "excluir" = inativar (só sem agendamentos em aberto)
```

### 9.4 Agendamentos e notificações

Ver seções 5.3 (`INSERT`), 5.4 (validação), 5.5 (cancelar) e 6 (marcar notificação como lida).

---

## 10. Auditoria (log)

### 10.1 Gravação — `db.registrar_log`

Chamada em **toda** alteração, na mesma transação do dado alterado:

```sql
INSERT INTO Log_alteracao (Data_Hora, Usuario, Tabela, ID_Registro, Acao, Detalhes)
VALUES (?,?,?,?,?,?);
```
`Usuario` = `admin:<login>`, `tutor:<id>` ou `sistema`.

### 10.2 Consulta — `admin_log`

```sql
SELECT * FROM Log_alteracao
 WHERE Usuario LIKE ? OR Tabela LIKE ? OR Acao LIKE ? OR Detalhes LIKE ?   -- busca opcional (%texto%)
 ORDER BY ID_Log DESC LIMIT 300;
```

---

## 11. Migrações e inicialização

### 11.1 `db.migrar()` — `db.py`

```sql
PRAGMA foreign_keys = ON;                                -- em toda conexão (db.conectar)
PRAGMA user_version;                                     -- versão atual do esquema
PRAGMA user_version = 3;  /  PRAGMA user_version = 4;    -- grava a versão após cada etapa
```

Dados iniciais que exigem *hash* (feitos em Python, pois não dá em SQL puro):

```sql
INSERT OR IGNORE INTO Usuario_admin (Nome, Login, Senha_hash) VALUES (?,?,?);   -- admin padrão
UPDATE Cliente SET Senha_hash = ? WHERE Senha_hash IS NULL;                      -- senha demo dos tutores
```

### 11.2 Scripts de migração — `Database/`

| Script | Principais comandos |
|--------|---------------------|
| `script_criacao_banco.sql` | `CREATE TABLE IF NOT EXISTS` (7 tabelas), `CREATE UNIQUE INDEX` (`uq_animal_cliente`, `uq_agendamento_animal`, `uq_agendamento_profissional_horario` parcial), `CREATE INDEX` nas FKs e datas, `CREATE TRIGGER trg_block_delete_*` |
| `script_migracao_v2.sql` | Recria `Agendamento`, `Historico_saude` e `Anexo_midia` (criar `_new` → copiar com `INSERT ... SELECT` → `DROP` → `ALTER TABLE ... RENAME`), tabela temporária `_validacao` com `CHECK (qtd = 0)` que aborta a transação se houver dados inconsistentes, `PRAGMA foreign_key_check` ao final |
| `script_migracao_v3.sql` | `ALTER TABLE ... ADD COLUMN Ativo` (5 tabelas) e `Senha_hash`; `CREATE UNIQUE INDEX uq_cliente_email ON Cliente(lower(Email)) WHERE Email IS NOT NULL`; `UPDATE Agendamento SET status='Realizado' WHERE status='Concluído'`; triggers de validação de status; `CREATE TABLE` de `Profissional_Servico`, `Usuario_admin`, `Log_alteracao`, `Notificacao`; `INSERT OR IGNORE INTO Profissional_Servico ... SELECT DISTINCT` (carga inicial a partir dos agendamentos) |
| `script_migracao_v4.sql` | `CREATE TABLE Triagem_IA` com `CHECK`s e FK composta; 3 índices; trigger `trg_block_delete_triagem_ia` |
| `script_insercao_registros.sql` | 20 comandos `INSERT` de exemplo (clientes, profissionais, serviços, animais, agendamentos, histórico, anexos), respeitando a ordem das chaves estrangeiras |

Triggers de proteção (padrão repetido por tabela):

```sql
CREATE TRIGGER IF NOT EXISTS trg_block_delete_cliente
BEFORE DELETE ON Cliente
BEGIN
    SELECT RAISE(ABORT, 'Operacao DELETE nao permitida na tabela Cliente. Utilize apenas consulta, inclusao e alteracao.');
END;

CREATE TRIGGER IF NOT EXISTS trg_agendamento_status_insert
BEFORE INSERT ON Agendamento
WHEN NEW.status NOT IN ('Agendado', 'Realizado', 'Cancelado')
BEGIN
    SELECT RAISE(ABORT, 'Status invalido. Use: Agendado, Realizado ou Cancelado.');
END;
```
(`trg_agendamento_status_update` é equivalente, com `BEFORE UPDATE OF status`.)

---

## 12. Backup

`app.py` (`admin_backup`) não usa SQL textual: chama a API de backup do SQLite (`Connection.backup`), que gera uma cópia consistente. Em seguida registra a ação:

```sql
INSERT INTO Log_alteracao (...) VALUES (...);   -- Tabela='Banco', Acao='backup'
```

---

## 13. Scripts e ferramentas

### 13.1 `tools/carregar_dados_demo.py` (dados fictícios, repetível)

Usa `INSERT OR IGNORE` (respeitando as chaves únicas) e consultas de apoio para obter IDs:

```sql
INSERT OR IGNORE INTO Servico (Nome_Servico, Categoria, duracao_min, Preco, Descricao) VALUES (?,?,?,?,?);
INSERT OR IGNORE INTO Profissional (Nome, CRMV, Especialidade, Telefone) VALUES (?,?,?,?);
INSERT OR IGNORE INTO Profissional_Servico VALUES (?,?);
INSERT OR IGNORE INTO Cliente (Nome, Endereco, Telefone, CPF, Email, Senha_hash) VALUES (?,?,?,?,?,?);
INSERT INTO Animal (ID_cliente, nome, especie, raca, data_nascimento, sexo, porte) VALUES (...);
INSERT INTO Agendamento (Data_Hora, status, ID_Servico, ID_Cliente, ID_Animal, ID_Profissional) VALUES (...);
INSERT INTO Historico_saude (ID_animal, ID_Profissional, ID_Agendamento, data_registro, tipo_registro, descricao) VALUES (...);
INSERT INTO Anexo_midia (id_historico, url_midia, tipo_midia) VALUES (?, ?, 'pdf');
INSERT INTO Log_alteracao (Data_Hora, Usuario, Tabela, ID_Registro, Acao, Detalhes) VALUES (...);

SELECT ID_Profissional FROM Profissional WHERE Nome LIKE ?;
SELECT Id_servico FROM Servico WHERE Nome_Servico=?;
SELECT ID_Cliente FROM Cliente WHERE lower(Email)=?;
SELECT ID_animal, ID_cliente FROM Animal WHERE nome=? ORDER BY ID_animal;
SELECT DISTINCT ID_Cliente FROM Agendamento;
```

### 13.2 `tools/gerar_der_mermaid.py` e `tools/gerar_der_imagem.py` (leem o esquema real)

```sql
PRAGMA user_version;
SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;
PRAGMA table_info(<tabela>);          -- colunas, tipos e chave primária
PRAGMA foreign_key_list(<tabela>);    -- relacionamentos desenhados no DER
```

---

## 14. Padrões e técnicas SQL usadas

| Técnica | Exemplo | Para quê |
|---------|---------|----------|
| Parâmetros posicionais `?` | `WHERE ID_animal=? AND ID_cliente=?` | Evitar injeção de SQL |
| `LIKE '%texto%'` | busca em listas e no log | Pesquisa por trecho |
| `lower(Email)=?` | login do tutor | E-mail sem diferenciar maiúsculas |
| `date(Data_Hora)=?` | painel, filtros, limites da triagem | Comparar só a parte da data |
| `COUNT(*)` | painel, bloqueios, limites | Indicadores e regras |
| `SELECT 1 ... .fetchone() is None` | verificações de existência | Testar sem trazer colunas |
| `JOIN` de 2 a 4 tabelas | agendamentos, histórico | Nomes legíveis (cliente, animal, serviço…) |
| Subconsulta correlacionada | `ultima_notif`, `servicos` do profissional | Valor agregado por linha |
| `group_concat` | serviços de cada profissional | Lista numa única coluna |
| `CASE` no `SELECT`/`ORDER BY` | ordenação da triagem; rótulo "(inativo)" | Ordem de prioridade |
| `ORDER BY (condição) DESC` | pendentes primeiro | Booleano como 0/1 |
| `LIMIT` | painel (6), notificações (200), log/triagens (300), triagem do tutor (20) | Limitar resultado |
| `COALESCE(MAX(...), 0)` | último login ok | Valor padrão quando não há linhas |
| `INSERT OR IGNORE` | cargas iniciais e de demonstração | Idempotência |
| `cursor.lastrowid` | após `INSERT` | Obter o ID gerado para o log |
| `executemany` | habilitações do profissional | Várias inserções de uma vez |
| Exclusão lógica (`Ativo`) | `UPDATE ... SET Ativo=0` | Preservar histórico (RNF02) |
| Transação + `commit`/`rollback` | todas as gravações | Dado e log juntos ou nada |
| `PRAGMA user_version` | `db.migrar()` | Controle de versão do esquema |

---

## 15. Observações sobre desempenho

Os índices existentes (veja [DER](DER-v4.md) e os scripts) cobrem bem as consultas atuais, que operam sobre volumes pequenos. Pontos a observar se a base crescer:

- **`date(coluna)=?`** (painel, filtros, limites da triagem) aplica função na coluna e **impede o uso do índice** `idx_agendamento_data` / `idx_triagem_cliente_data` para a parte da data. Alternativa: comparar por faixa (`Data_Hora >= ? AND Data_Hora < ?`).
- **`LIKE '%texto%'`** (busca) sempre varre a tabela; é aceitável para cadastros pequenos.
- **`GET /api/dados`** carrega `Profissional_Servico` e `Anexo_midia` **inteiras** (não filtradas por tutor) e filtra em Python; o conteúdo devolvido é só o do tutor, mas a leitura cresce com a base. Pode ser filtrada com `JOIN` por animal/histórico do tutor.
- **Listagens sem paginação:** agendamentos, histórico e cadastros trazem todas as linhas; apenas log, notificações e triagens têm `LIMIT`.
- Índices úteis já existentes: `idx_agendamento_cliente`, `idx_agendamento_profissional`, `idx_historico_animal`, `idx_notificacao_cliente (ID_Cliente, Lida)`, `idx_triagem_cliente_data`, `idx_triagem_status`, `idx_log_data`, e os índices únicos de CPF, CRMV, nome de serviço, login e `lower(Email)`.
- Não há índice em `Log_alteracao(Tabela, Acao, Detalhes)`; a verificação de tentativas de login filtra por `Tabela='Login'` e `Detalhes`. Com a tabela muito grande, vale um índice composto.
