# UnaTopPet — Funcionalidades e Tecnologias Utilizadas

Documentação técnica e funcional do sistema **UnaTopPet (Pets Una)**, uma aplicação web completa para gestão de clínica veterinária e pet shop composta por **área administrativa**, **aplicativo mobile do tutor**, **portal web responsivo** e **módulo de triagem veterinária assistida por IA**, todos integrados ao mesmo banco de dados relacional SQLite.

---

## 1. Visão Geral da Arquitetura

O projeto adota uma arquitetura monolítica modular em **Python + Flask**, combinando:

- **Renderização no servidor (SSR com Jinja2)** para a área administrativa (`/admin`).
- **API REST em JSON (`/api/...`)** consumida por duas interfaces de tutor construídas em HTML5 + JavaScript puro que compartilham a mesma lógica (`static/tutor/app.js`):
  - **Aplicativo Mobile do Tutor** (`/` — `static/tutor/index.html`).
  - **Portal Web Responsivo do Tutor** (`/web` — `static/web/index.html`).
- **Motor híbrido de triagem veterinária**, combinando regras determinísticas locais (`triagem_regras.py`) com análise multimodal opcional via API REST do **Google Gemini** (`triagem_ia.py`).
- **Banco de dados relacional embarcado em SQLite** (`Database/clinica_veterinaria.db`), com integridade referencial rigorosa, triggers de proteção contra exclusão física e migrações versionadas automaticamente.

```mermaid
flowchart LR
    subgraph Cliente["Interfaces do Usuário"]
        M["App Mobile do Tutor<br/>(/)"]
        W["Portal Web do Tutor<br/>(/web)"]
        A["Área Administrativa<br/>(/admin)"]
    end

    subgraph Backend["Servidor Flask (app.py)"]
        API["API JSON (/api/*)"]
        SSR["Views Admin (Jinja2)"]
        REG["Regras de Negócio<br/>(regras.py / entidades.py)"]
        SEC["Segurança e CSRF<br/>(seguranca.py)"]
        TRI["Triagem Híbrida<br/>(triagem_regras.py + triagem_ia.py)"]
    end

    subgraph Externos["Dados e Serviços"]
        DB[("SQLite v4<br/>clinica_veterinaria.db")]
        GEM["Google Gemini REST API<br/>(ou Modo Simulado)"]
        WA["WhatsApp Click-to-Chat<br/>(wa.me)"]
    end

    M -->|fetch + JSON| API
    W -->|fetch + JSON| API
    A -->|HTTP + Forms| SSR

    API --> SEC
    SSR --> SEC
    API --> REG
    SSR --> REG
    API --> TRI

    REG --> DB
    SEC --> DB
    TRI --> DB
    TRI -.->|HTTPS REST opcional| GEM
    SSR -.->|Link pré-preenchido| WA
```

---

## 2. Funcionalidades do Sistema

### 2.1 Área Administrativa (`/admin`)

Voltada aos funcionários e médicos-veterinários da clínica, com acesso protegido por login e sessão.

- **Painel Inicial (Dashboard — `/admin`)**
  - Exibe contadores em tempo real de clientes, animais, profissionais e serviços ativos, agendamentos em aberto, agendamentos do dia, triagens de IA pendentes e alertas de emergência pendentes.
  - Lista os **próximos agendamentos** e destaca **agendamentos atrasados** ainda em aberto.
  - Exibe alerta visual de segurança enquanto o administrador conectado estiver utilizando a senha padrão de demonstração (`admin123`).

- **Gestão de Cadastros Básicos (RF01 a RF04, RF12)**
  - **Clientes (tutores)**: cadastro, pesquisa por nome/CPF/telefone/e-mail, edição, redefinição de senha de acesso ao aplicativo do tutor, inativação e reativação.
  - **Animais**: cadastro vinculado a um tutor ativo (espécie, raça, data de nascimento, sexo e porte), pesquisa, edição, atalho direto para o prontuário do animal, inativação e reativação (exigindo tutor ativo).
  - **Profissionais**: cadastro com registro profissional (`CRMV`), especialidade e telefone, além da definição N:N dos **serviços habilitados** para cada profissional (`Profissional_Servico`).
  - **Serviços**: cadastro com nome único, categoria, duração em minutos, preço (R$) e descrição.
  - Os quatro cadastros compartilham uma camada declarativa em `entidades.py` e templates genéricos (`lista.html` e `form.html`), reduzindo duplicação de código.
  - **Validação e normalização automática (`regras.py`)**: valida campos obrigatórios, formata CPF (11 dígitos) e telefone (10 ou 11 dígitos), normaliza e-mails em minúsculas, impede datas de nascimento no futuro e exige valores numéricos positivos.

- **Exclusão Lógica e Integridade Referencial (RNF02)**
  - Triggers no banco bloqueiam operações `DELETE` físicas para preservar o histórico clínico e cadastral.
  - A exclusão no sistema é **lógica (`Ativo = 0`)**, com opção de filtro para visualizar e reativar registros inativos.
  - Bloqueios de integridade impedem inativar registros que possuam dependentes ativos (ex.: cliente com animais ativos ou agendamentos em aberto; animal, profissional ou serviço com agendamentos em aberto).

- **Gestão de Agendamentos (RF05 a RF07)**
  - Listagem com filtros combinados por **data**, **profissional**, **nome do cliente** e **status** (`Agendado`, `Realizado`, `Cancelado`).
  - Formulário dinâmico que filtra automaticamente os animais do cliente selecionado e os profissionais habilitados para o serviço escolhido.
  - **Regras de negócio validadas (`regras.validar_agendamento`)**:
    - Verifica se cliente, animal, profissional e serviço existem e estão ativos.
    - Confirma que o animal pertence ao cliente selecionado.
    - Exige que o profissional esteja habilitado para o serviço.
    - Impede agendamentos em datas/horários passados (usando o horário de Brasília).
    - Respeita o horário de funcionamento da clínica (segunda a sexta das 08h às 18h; sábado das 08h às 12h; domingo fechado), considerando o horário de término conforme a duração do serviço.
    - Impede sobreposição de horários para o mesmo profissional (validado por intervalo na aplicação e reforçado por índice único parcial no banco).
  - Ações rápidas na agenda: **reagendar**, marcar como **Realizado**, **cancelar**, registrar atendimento no prontuário e **notificar o tutor**.

- **Histórico de Saúde / Prontuário e Anexos (RF08 a RF10)**
  - Registro de atendimentos (`Atendimento Clínico`, `Consulta Especializada`, `Vacina`, `Exame`, `Cirurgia`, `Observação`) com data/hora, animal, profissional responsável e descrição.
  - Permite vincular o atendimento a um agendamento prévio (não cancelado), garantindo consistência de animal e **atualizando automaticamente o status do agendamento para `Realizado` (RF09)**.
  - Suporte a **anexos de mídia** (`Anexo_midia`) referenciando URLs/caminhos classificados como `imagem`, `pdf` ou `outro`.
  - Consulta filtrável por animal, termo de busca e registros inativos, com inativação/reativação lógica.

- **Notificações ao Tutor ("Pronto para buscar")**
  - A partir de agendamentos em aberto, o funcionário dispara um aviso gravado em `Notificacao` que aparece imediatamente na tela inicial do aplicativo/portal do tutor.
  - Disponibiliza atalho de **WhatsApp (click-to-chat via `wa.me`)** com mensagem personalizada contendo o nome do tutor e do animal.
  - Tela dedicada `/admin/notificacoes` para histórico das notificações enviadas e status de leitura.

- **Revisão Clínica das Triagens por IA (`/admin/triagens`)**
  - Fila ordenada automaticamente por prioridade: **pendentes primeiro**, depois **maior gravidade** (`emergencia` > `prioritaria` > `rotina` > `nao_avaliada`) e mais recentes.
  - Filtros por urgência, status (`Pendente`/`Revisada`), animal e data.
  - Tela de detalhe com dados do pet (incluindo idade calculada), sintomas relatados, respostas rápidas, origem da avaliação (`gemini`, `simulado` ou `regra`), resultado apresentado ao tutor e formulário para marcar como **Revisada** com observação clínica (até 500 caracteres), registrando autor e data/hora.

- **Gestão de Usuários Administrativos e Minha Conta (`/admin/usuarios` e `/admin/conta`)**
  - Criação, edição, redefinição de senha, inativação e reativação de administradores.
  - Alteração da própria senha com política mínima: ao menos 8 caracteres, confirmação obrigatória, proibição de usar a senha padrão (`admin123`) ou senha igual ao login.
  - Proteções operacionais: impede excluir o próprio usuário, impede excluir o último administrador ativo e revoga imediatamente o acesso caso um administrador logado seja inativado.

- **Auditoria e Backup do Banco (RF11 e RNF05)**
  - **Log de alterações (`/admin/log`)**: registra automaticamente data/hora (Brasília), usuário (`admin:<login>`, `tutor:<id>` ou `sistema`), tabela, ID do registro, ação e detalhamento das mudanças (incluindo *diff* campo a campo), com busca textual.
  - **Backup consistente (`/admin/backup`)**: gera e disponibiliza para download uma cópia íntegra do banco SQLite utilizando a API nativa de backup online (`sqlite3.Connection.backup()`), registrando o download no log.

---

### 2.2 Aplicativo Mobile (`/`) e Portal Web Responsivo do Tutor (`/web`)

Ambas as interfaces entregam os mesmos recursos ao tutor, consumindo a API `/api/...` e sincronizando diretamente com o banco de dados:

- **Autenticação e Auto-cadastro**
  - Login por e-mail e senha, criação de nova conta de tutor (RF01) com validação completa e retomada automática de sessão ativa ao recarregar a página.
- **Tela Inicial (Dashboard do Tutor)**
  - Exibição de avisos não lidos do pet shop ("pronto para buscar") com confirmação ("Entendi").
  - Card de destaque com o próximo agendamento confirmado.
  - Lista/grid de pets cadastrados, contadores resumo (no portal web) e atalhos rápidos.
- **Meus Pets e Prontuário de Saúde**
  - Cadastro, edição e remoção (exclusão lógica) dos próprios pets.
  - Visualização dos dados cadastrais (espécie, raça, sexo, porte, nascimento e idade calculada) e consulta **somente leitura** ao histórico de saúde e anexos registrados pela clínica.
- **Agenda do Tutor**
  - Listagem ordenada de agendamentos (em aberto, realizados e cancelados) com profissional, data/hora e valor.
  - Modal de novo agendamento que filtra os profissionais habilitados para o serviço selecionado, impede escolha de horário passado e aplica todas as regras da clínica no servidor.
  - Cancelamento de agendamentos em aberto pelo próprio tutor.
- **IA Vet — Triagem Veterinária Preliminar**
  - Seleção do pet, relato dos sintomas (10 a 1000 caracteres), duração (`hoje`, `1 a 3 dias`, `mais de 3 dias`), 4 perguntas rápidas (`sim`/`não`: come normalmente, bebe água, está ativo, vômito/diarreia) e envio opcional de foto.
  - **Redimensionamento de imagem no navegador**: fotos selecionadas são redimensionadas via HTML5 Canvas para no máximo `1024px` (JPEG qualidade 80%) antes do envio em base64; no servidor, são validadas por tipo MIME, tamanho (máx. 4 MB) e assinatura binária (*magic bytes*) e **nunca são gravadas no banco**.
  - **Classificação híbrida em 3 etapas**:
    1. **Regras fixas de emergência e prioridade (`triagem_regras.py`)**: executam sempre antes da IA. Normalizam o texto (sem acento/pontuação), aplicam expressões regulares compiladas e ignoram trechos precedidos por negações (ex.: *"não teve convulsão"*, *"sem sangramento"*). Também avaliam combinações das perguntas rápidas e vulnerabilidade de filhotes (< 4 meses). Se identificar emergência, responde imediatamente sem chamar a IA.
    2. **Avaliação por IA (`triagem_ia.py`)**: anonimiza o texto removendo e-mails, sequências numéricas (telefone, CPF, CEP) e nomes do tutor/animal; envia apenas espécie, porte, sexo, idade, respostas, sintomas anonimizados e foto opcional ao Gemini com instruções de segurança contra diagnóstico, prescrição de medicamentos e *prompt injection* (`<<<DADOS ... DADOS>>>`). A resposta JSON é rigorosamente validada; qualquer erro de rede/cota/formato resulta em `Não avaliada` com orientação segura (nunca erro HTTP 500). Sem `GEMINI_API_KEY`, roda em **Modo Simulado** claramente sinalizado.
    3. **Decisão conservadora**: a urgência final é sempre a mais grave entre a regra e a IA — a IA nunca consegue rebaixar um alerta das regras fixas.
  - **Cotas e histórico**: controle de limite diário por tutor (padrão 5/dia) e limite global diário de chamadas ao Gemini (padrão 60/dia); exibição do histórico das últimas triagens do tutor com indicação de revisão pela clínica e atalho para agendar consulta (suprimido em casos de emergência).

---

### 2.3 Segurança, Privacidade e Confiabilidade

- **Armazenamento seguro de senhas**: hashing com salt via `werkzeug.security` (`generate_password_hash` / `check_password_hash`) para tutores e administradores.
- **Proteção contra força bruta (`seguranca.py`)**: 5 tentativas incorretas em uma janela de 10 minutos bloqueiam temporariamente o login (HTTP `429`), tanto no admin quanto no app do tutor; os registros ficam em `Log_alteracao` para sobreviver a reinicializações do servidor e um login válido zera a contagem.
- **Proteção CSRF**:
  - Formulários HTML do admin exigem token aleatório de sessão (`_csrf`) comparado com `secrets.compare_digest`.
  - Requisições de escrita na API (`/api/*`) exigem cabeçalho `X-Requested-With: fetch`.
  - Cookies de sessão configurados com `SESSION_COOKIE_SAMESITE = "Lax"`.
- **Prevenção a SQL Injection e XSS**:
  - Todas as consultas SQL utilizam parâmetros preparados (`?`).
  - Escape automático no Jinja2 (admin) e função explícita `esc()` no front-end (`static/tutor/app.js`).
- **Fuso horário padronizado (`regras.agora()`)**: toda geração de data/hora usa `America/Sao_Paulo` (horário de Brasília), evitando divergências quando hospedado em servidores UTC.
- **Gestão segura de segredos (`config.py`)**: leitura de `.env` fora do controle de versão (`.gitignore`), com prioridade para variáveis de ambiente do servidor e flag `UNATOPPET_SEM_ENV=1` para isolar os testes automatizados da chave real da API.

---

## 3. Tecnologias Utilizadas

### 3.1 Back-end e Runtime

| Tecnologia | Versão / Origem | Papel no Projeto | Onde é Utilizada |
| :--- | :--- | :--- | :--- |
| **Python** | Python 3 (3.9+ recomendado para `zoneinfo`) | Linguagem principal do servidor, regras de negócio, scripts utilitários e testes | Todo o back-end (`app.py`, `db.py`, `regras.py`, `entidades.py`, `seguranca.py`, `triagem_*.py`, `config.py`, `tools/`, `tests/`) |
| **Flask** | `>= 3.0` (`requirements.txt`) | Microframework web: roteamento, sessões assinadas, contexto por requisição (`g`), flash messages, entrega de arquivos estáticos/downloads, endpoints JSON e `test_client()` | `app.py`, `db.py`, `tests/` |
| **Werkzeug** | Instalado com o Flask | Hashing e verificação segura de senhas (`generate_password_hash`, `check_password_hash`) e camada WSGI | `app.py`, `db.py`, `tools/carregar_dados_demo.py` |
| **Jinja2** | Instalado com o Flask | Motor de templates HTML server-side com herança de layout, partials, macros e filtros customizados (`brl`, `data_br`, `datahora_br`, `datahora_input`) | `templates/admin/*.html` (18 arquivos) |
| **tzdata** | `>= 2024.1` (`requirements.txt`) | Base de dados IANA de fusos horários para suporte confiável a `ZoneInfo("America/Sao_Paulo")` em qualquer sistema operacional | `regras.py` |
| **Biblioteca Padrão Python** | Nativa | Acesso ao banco (`sqlite3`), cliente HTTP REST (`urllib.request`, `urllib.error`), regex (`re`), normalização Unicode (`unicodedata`), criptografia de tokens (`secrets`), datas/fuso (`datetime`, `zoneinfo`), manipulação de JSON/Base64/arquivos (`json`, `base64`, `io`, `tempfile`, `shutil`) | Todos os módulos Python (zero dependências externas além de `Flask` e `tzdata`) |
| **Carregador `.env` próprio** | Nativo (`config.py`) | Leitura de segredos e parâmetros locais (`.env`) sem depender de `python-dotenv`, mantendo prioridade para variáveis de ambiente do servidor | `config.py`, `app.py`, `tools/testar_gemini.py` |

### 3.2 Banco de Dados e Persistência

| Tecnologia | Papel no Projeto | Onde é Utilizada |
| :--- | :--- | :--- |
| **SQLite 3** | SGBD relacional embarcado em arquivo único (`clinica_veterinaria.db`), atendendo ao RNF01 com zero configuração de servidor de banco | `Database/clinica_veterinaria.db`, `db.py` |
| **SQL (DDL/DML, Triggers, Índices e CHECKs)** | Definição do esquema, chaves estrangeiras simples e compostas (`PRAGMA foreign_keys = ON`), índices de consulta e índice único parcial para agenda, triggers `BEFORE DELETE` (bloqueio de exclusão física) e validação de status | `Database/script_criacao_banco.sql`, `script_migracao_v2.sql`, `script_migracao_v3.sql`, `script_migracao_v4.sql`, `script_insercao_registros.sql` |
| **Versionamento de Schema (`PRAGMA user_version`)** | Controle automático e idempotente de migrações de banco (v2 → v3 → v4) na inicialização, com backup automático prévio (`_backup_v2.db`, `_backup_v3.db`) | `db.py` (`migrar()`) |
| **SQLite Online Backup API** | Geração de cópia de segurança consistente em memória/disco para download administrativo (`db.backup()`) | `app.py` (`/admin/backup`) |

### 3.3 Front-end e Identidade Visual

| Tecnologia | Papel no Projeto | Onde é Utilizada |
| :--- | :--- | :--- |
| **HTML5** | Estrutura semântica das interfaces do tutor (mobile e web) e dos templates da área administrativa | `static/tutor/index.html`, `static/web/index.html`, `templates/admin/*.html` |
| **JavaScript (ES6+ / Vanilla JS)** | Lógica completa da interface do tutor sem frameworks externos: estado em memória, navegação por abas, modais, consumo assíncrono via `Fetch API`, formatação (`Intl`/`toLocaleString`) e proteção contra XSS | `static/tutor/app.js`, `static/brand/theme.js` e scripts inline no admin (`agendamento_form.html`, etc.) |
| **HTML5 Canvas API & Object URLs** | Redimensionamento e compressão de imagens no navegador (`1024px`, JPEG 80%) com pré-visualização e codificação Base64 para a triagem | `static/tutor/app.js` (`reduzirImagem()`) |
| **Tailwind CSS (via CDN)** | Estilização utilitária responsiva com paleta personalizada da marca (`primary`, `accent`, `bgLight`) e sombras customizadas | `static/brand/theme.js`, `static/tutor/index.html`, `static/web/index.html`, `templates/admin/base.html` |
| **CSS3 Customizado** | Design system próprio com variáveis CSS (`--utp-*`), estilos de botões, formulários, cards, badges, avisos e layout responsivo | `static/brand/brand.css`, `static/css/marca.css` |
| **Google Fonts (`Inter` e `Poppins`)** | Tipografia padronizada (Inter para leitura/interface e Poppins para títulos/marca) | Carregada via CDN nos arquivos HTML |
| **SVG Sprite (`icons.svg`)** | Conjunto de ícones vetoriais leves carregados sob demanda com `<svg><use href="..."/></svg>` | `static/brand/icons.svg`, `static/tutor/index.html`, `static/web/index.html`, `static/tutor/app.js` |

### 3.4 Inteligência Artificial e Processamento de Texto

| Tecnologia | Papel no Projeto | Onde é Utilizada |
| :--- | :--- | :--- |
| **Google Gemini REST API (`v1beta`)** | Análise multimodal (texto + imagem opcional em `inline_data` Base64) para classificação preliminar de urgência e orientações seguras em JSON estruturado (`responseMimeType: "application/json"`, `temperature: 0.2`, modelo padrão `gemini-3.8-flash`). Integrada diretamente via `urllib.request`, sem SDK de terceiros | `triagem_ia.py` (`ProvedorGemini`), `tools/testar_gemini.py` |
| **Provedor Simulado (Mock Interno)** | Permite demonstração e desenvolvimento offline sem chave de API, marcando explicitamente resultados como simulação | `triagem_ia.py` (`ProvedorSimulado`) |
| **Expressões Regulares + Normalização Unicode** | Motor determinístico de regras de emergência/prioridade com detecção de negações e rotina de anonimização de dados pessoais (PII) antes de envio externo | `triagem_regras.py`, `triagem_ia.py` (`anonimizar()`) |

### 3.5 Integrações Externas, Testes, Ferramentas e Publicação

| Tecnologia | Versão / Origem | Papel no Projeto | Onde é Utilizada |
| :--- | :--- | :--- | :--- |
| **WhatsApp Click-to-Chat (`wa.me`)** | URL scheme público | Atalho sem custo para o funcionário enviar aviso de retirada do pet com mensagem pré-preenchida | `app.py` (`link_whatsapp`), `templates/admin/` |
| **Testes Automatizados Python** | Scripts próprios + `Flask test_client` | Testes de CRUD, integridade, fuso horário, segurança, contas, triagem (regras, anonimização, limites e revisão) em banco SQLite temporário e 100% offline | `tests/test_crud.py`, `tests/test_correcoes.py`, `tests/test_triagem.py` |
| **Node.js + JSDOM** | `jsdom ^31.0.1` (`tests/ui/package.json`) | Teste *smoke* de interface do aplicativo do tutor em DOM/navegador simulado com `CookieJar` e `fetch` reais contra o servidor local | `tests/ui/smoke_tutor.js`, `tests/ui/package.json` |
| **Mermaid (`erDiagram`)** | Markdown | Documentação viva do Diagrama Entidade-Relacionamento gerada automaticamente a partir dos metadados (`PRAGMA`) do banco SQLite | `tools/gerar_der_mermaid.py`, `docs/DER-v4.md` |
| **Scripts Utilitários CLI** | Python | Teste diagnóstico da chave/modelos Gemini e carga idempotente de massa de dados fictícia para demonstração | `tools/testar_gemini.py`, `tools/carregar_dados_demo.py` |
| **Git + Especificações (Spec Kit / Markdown)** | Markdown | Controle de versão e planejamento estruturado em especificações, planos e listas de tarefas | `specs/`, `.specify/`, `docs/` |
| **PythonAnywhere (WSGI)** | Hospedagem em nuvem | Ambiente de publicação documentado, incluindo suporte a proxy de saída (`TRIAGEM_PROXY`) para planos gratuitos | `docs/publicacao-pythonanywhere.md`, `triagem_ia.py` |

---

## 4. Modelo de Dados (SQLite — Versão 4)

O banco `Database/clinica_veterinaria.db` possui **12 tabelas** com chaves estrangeiras ativas:

| Tabela | Finalidade |
| :--- | :--- |
| `Cliente` | Cadastro de tutores (dados pessoais, CPF único, e-mail único, `Senha_hash` para login e flag `Ativo`). |
| `Animal` | Pets vinculados a um cliente (`ID_cliente`), com espécie, raça, nascimento, sexo, porte e `Ativo`. |
| `Profissional` | Veterinários e demais profissionais (CRMV único, especialidade, telefone e `Ativo`). |
| `Servico` | Catálogo de serviços da clínica (nome único, categoria, duração em minutos, preço e `Ativo`). |
| `Profissional_Servico` | Tabela associativa N:N definindo quais serviços cada profissional está habilitado a executar. |
| `Agendamento` | Agendamentos com vínculo ao cliente, animal (FK composta garantindo pertencimento), serviço e profissional; status restrito a `Agendado`, `Realizado` ou `Cancelado`. |
| `Historico_saude` | Prontuário clínico do animal com profissional responsável, vínculo opcional ao agendamento (FK composta), tipo de registro, descrição e `Ativo`. |
| `Anexo_midia` | Referências (URL/caminho e tipo) de exames, fotos ou PDFs vinculados a um registro de `Historico_saude`. |
| `Notificacao` | Avisos enviados pela clínica ao tutor (ex.: animal pronto para buscar), com canal, data de envio e flag `Lida`. |
| `Triagem_IA` | Registro das triagens feitas pelos tutores (sintomas, duração, respostas JSON, indicador `Tem_Foto`, urgências de regra/IA/final, resultado JSON, origem e revisão clínica). |
| `Usuario_admin` | Contas de acesso à área administrativa (nome, login único, `Senha_hash` e `Ativo`). |
| `Log_alteracao` | Trilha de auditoria de todas as inclusões, alterações, inativações, reativações, backups e tentativas de login. |

---

## 5. Mapa Resumido de Rotas e Endpoints

### Interfaces Web e Área Administrativa

| Rota | Métodos | Descrição |
| :--- | :--- | :--- |
| `/` | `GET` | Aplicativo mobile do tutor (`static/tutor/index.html`). |
| `/web` | `GET` | Portal web responsivo do tutor (`static/web/index.html`). |
| `/admin/login` · `/admin/logout` | `GET`, `POST` | Autenticação e encerramento de sessão administrativa. |
| `/admin` | `GET` | Painel inicial com indicadores e agenda resumida. |
| `/admin/<ent>` (`clientes`, `animais`, `profissionais`, `servicos`) | `GET`, `POST` | Listagem, criação (`/novo`), edição (`/<id>/editar`), inativação (`/<id>/inativar`) e reativação (`/<id>/reativar`). |
| `/admin/agendamentos` | `GET`, `POST` | Listagem com filtros, criação/reagendamento, cancelamento, marcação como realizado e envio de notificação. |
| `/admin/historico` | `GET`, `POST` | Consulta, registro/edição de prontuário com anexos, inativação e reativação. |
| `/admin/triagens` · `/admin/triagens/<id>` | `GET`, `POST` | Fila de triagens por IA, visualização detalhada e registro de revisão clínica (`/revisar`). |
| `/admin/notificacoes` · `/admin/log` · `/admin/backup` | `GET` | Histórico de notificações, auditoria pesquisável e download de backup SQLite. |
| `/admin/usuarios` · `/admin/conta` | `GET`, `POST` | Gerenciamento de contas administrativas e troca da própria senha. |

### API JSON do Aplicativo e Portal do Tutor

| Endpoint | Método | Descrição |
| :--- | :--- | :--- |
| `/api/login` · `/api/cadastro` · `/api/logout` | `POST` | Autenticação, auto-cadastro e logout do tutor. |
| `/api/dados` | `GET` | Carga consolidada (tutor, pets, serviços, profissionais, agendamentos, histórico, notificações, triagens e configuração da triagem). |
| `/api/pets` · `/api/pets/<id>` | `POST`, `PUT`, `DELETE` | Cadastro, atualização e exclusão lógica dos pets do tutor autenticado. |
| `/api/agendamentos` · `/api/agendamentos/<id>/cancelar` | `POST` | Criação (com validação completa de regras) e cancelamento de agendamentos do tutor. |
| `/api/notificacoes/<id>/lida` | `POST` | Marca um aviso do pet shop como lido. |
| `/api/triagem` · `/api/triagens` | `POST`, `GET` | Execução de nova triagem híbrida (regras + IA) e consulta ao histórico de triagens do tutor. |
