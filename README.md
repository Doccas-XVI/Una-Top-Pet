# UnaTopPet (Pets Una) — CRUD, área administrativa e aplicativo do tutor

Sistema em **Python + Flask + SQLite**. O protótipo mobile (`pets_una_prot_tipo_mobile.html`) agora lê e grava no banco `Database/clinica_veterinaria.db`, e existe uma área administrativa para os funcionários do pet shop.

Vídeo de apresentação https://www.youtube.com/watch?v=3bpKtGxRksw

<img width="1157" height="673" alt="image" src="https://github.com/user-attachments/assets/ca548606-df39-41db-8c33-983d1730cc89" />
<img width="1307" height="603" alt="Captura de tela 2026-11-28 203127" src="https://github.com/user-attachments/assets/ccf01581-5505-4199-ba6f-7af38d1fb239" />
<img width="1324" height="608" alt="Captura de tela 2026-11-28 203143" src="https://github.com/user-attachments/assets/3fa7d138-8732-43d3-bb26-492f6c3500a2" />
<img width="1322" height="603" alt="Captura de tela 2026-11-28 203157" src="https://github.com/user-attachments/assets/ed0305e2-88f9-4469-a3da-2822e09de587" />
<img width="1046" height="707" alt="Captura de tela 2026-11-28 203354" src="https://github.com/user-attachments/assets/c1eea6e2-7e4b-45bd-b1b8-8762a99ad725" />
<img width="1350" height="765" alt="Captura de tela 2026-11-28 203827" src="https://github.com/user-attachments/assets/7e16b44f-dce5-454e-8edf-d5bc1c21455b" />
<img width="1303" height="603" alt="Captura de tela 2026-11-28 204105" src="https://github.com/user-attachments/assets/f22cefad-2af8-4e68-8981-2fb1217b4343" />
<img width="1366" height="768" alt="Captura de tela 2026-11-28 204231" src="https://github.com/user-attachments/assets/9eb7cac6-2de3-40a1-a8f9-fc0987e2fcea" />
<img width="1366" height="768" alt="Captura de tela 2026-11-28 204309" src="https://github.com/user-attachments/assets/5879319d-825e-4f68-993b-dd0c430d0897" />





## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

| Endereço | O que é | Acesso de demonstração |
|----------|---------|------------------------|
| http://127.0.0.1:5000/ | Aplicativo do tutor (protótipo mobile ligado ao banco) | `ana.mendes@email.com` / `123456` (ou “Criar Conta”) |
| http://127.0.0.1:5000/web | Portal web responsivo do tutor, com os mesmos dados e recursos | mesma conta do tutor |
| http://127.0.0.1:5000/admin | Área administrativa do pet shop | `admin` / `admin123` |

> **Troque as senhas de demonstração** antes de qualquer uso real. As telas usam Tailwind e fontes via CDN, então precisam de internet.

Na **primeira execução** o sistema aplica `Database/script_migracao_v3.sql` (uma única vez) e antes cria o backup `Database/clinica_veterinaria_backup_v2.db`.

## Requisitos da minha parte

| Requisito | Onde está |
|-----------|-----------|
| CRUD de clientes, animais, profissionais, serviços | Admin → menus correspondentes (cadastrar, pesquisar, editar, excluir/reativar) |
| CRUD de agendamentos | Admin → Agendamentos (criar, filtrar por data/profissional/cliente/status, reagendar, cancelar) |
| CRUD de histórico de saúde | Admin → Histórico de saúde (incluindo anexos); consulta por animal (RF10) |
| Área administrativa | `/admin` com login, painel, log de alterações e backup do banco |
| Status do agendamento | **Agendado** → **Realizado** (botão “✔ Realizado” ou ao registrar o atendimento, RF09). Também existe **Cancelado** (RF07) |
| Notificação “pronto para buscar” | Botão 🔔 em Agendamentos + aviso no app do tutor + atalho WhatsApp. Avaliação completa em [`docs/avaliacao-notificacao.md`](docs/avaliacao-notificacao.md) |
| Aplicativos do tutor conectados ao banco | `static/tutor/` (mobile) e `static/web/` (web), usando a mesma lógica `static/tutor/app.js` e API `/api/...` |

Também cobre RF06 (valida profissional livre, horário de funcionamento e serviço habilitado), RF11 (log com data e usuário), RF12 (validação dos campos) e RNF05 (backup).

## Decisões importantes (conversar com o grupo)

1. **“Excluir” = exclusão lógica.** O banco bloqueia `DELETE` por trigger e os requisitos pedem “inativar” (RF01/RF02, RNF02). Então “Excluir” marca `Ativo = 0`: o registro some das listas, mas o histórico é preservado e pode ser reativado. Só é permitido se não houver dependentes ativos (ex.: cliente com animais ativos ou agendamentos em aberto). Agendamentos não são excluídos: são **cancelados**.
2. **Status:** o banco usava “Concluído”; virou **Realizado**. Foi mantido **Cancelado** porque o índice único de horário do profissional já o considera.
3. **Alterações no banco** (todas no `script_migracao_v3.sql`): coluna `Ativo` (Cliente, Animal, Profissional, Servico, Historico_saude), `Senha_hash` e e-mail único em Cliente, e as tabelas novas `Profissional_Servico`, `Usuario_admin`, `Log_alteracao` e `Notificacao`. **O DER (`DER_clinica_veterinaria_v2.*`) ainda não reflete essas mudanças** e precisa ser atualizado pelo grupo.
4. **Serviços por profissional:** a carga inicial vem dos agendamentos já existentes. Na base de exemplo, **Dra. Fernanda não tem serviço habilitado** até alguém marcar em Admin → Profissionais → Editar.
5. **Horário de funcionamento assumido:** segunda a sexta 8h–18h, sábado 8h–12h, domingo fechado (constante `HORARIO_FUNCIONAMENTO` em `regras.py`). Ajustar ao horário real.
6. **Anexo no agendamento:** o campo “Anexo de mídia” do protótipo foi removido da tela de agendamento, porque no banco o anexo pertence ao **histórico de saúde**, não ao agendamento.
7. **CPF:** valida só os 11 dígitos (sem dígito verificador), pois os CPFs de exemplo do banco não passariam.
8. O tutor **não edita histórico de saúde** no app (só consulta); quem registra é o profissional na área administrativa.

## Estrutura

```
app.py            rotas: área administrativa + API do tutor
db.py             conexão, migração automática, log de alterações
regras.py         validações e regras de agendamento
entidades.py      configuração dos cadastros simples (gera as telas genéricas)
templates/admin/  telas da área administrativa
static/tutor/     interface mobile do tutor e lógica compartilhada (index.html + app.js)
static/web/       portal web responsivo do tutor
static/brand/     identidade visual compartilhada entre as interfaces
Database/         banco, scripts SQL (inclui script_migracao_v3.sql) e DER
seguranca.py      limite de tentativas de login
triagem_regras.py regras fixas de emergência da triagem
triagem_ia.py     conversa com o Gemini, anonimização e validação da resposta
config.py         lê o arquivo .env (segredos fora do Git)
tools/            gerador do DER e carga de dados de demonstração
docs/             avaliação da notificação, DER, uso de IA
tests/            testes automáticos (test_crud.py e test_correcoes.py)
```

## Triagem com IA (fase 2)

Na aba **IA Vet** do app, o tutor escolhe o pet, descreve os sintomas, responde 4 perguntas rápidas e, se quiser, envia uma foto. O sistema devolve uma orientação preliminar: **Emergência**, **Atendimento prioritário**, **Consulta de rotina** ou **Não avaliada**, sempre com o aviso de que não é diagnóstico.

Como funciona, em ordem:
1. **Regras fixas de emergência** (`triagem_regras.py`) rodam primeiro. Se aparecer um sinal grave (convulsão, falta de ar, envenenamento etc.), o resultado é Emergência na hora, **sem chamar a IA**. A lista é inicial e **precisa ser revisada por um veterinário**.
2. **IA** (`triagem_ia.py`): Gemini, no plano gratuito. A resposta só é aceita se vier no formato combinado. Qualquer falha vira "Não avaliada", nunca um erro.
3. **Urgência final = a mais grave** entre a regra e a IA: a IA nunca rebaixa uma emergência.
4. Tudo é gravado em `Triagem_IA` (a foto **não** é guardada) e aparece em **Admin → Triagens (IA)**, onde a clínica revisa.

| Variável (arquivo `.env`) | Para quê | Padrão |
|---------------------------|----------|--------|
| `GEMINI_API_KEY` | Chave do Gemini. **Sem ela o sistema roda em modo SIMULAÇÃO**, claramente marcado na tela e no banco | vazio |
| `TRIAGEM_MODELO` | Modelo do Gemini | `gemini-3.8-flash` |
| `TRIAGEM_LIMITE_DIARIO` | Triagens por tutor por dia | 5 |
| `TRIAGEM_LIMITE_GLOBAL_DIARIO` | Chamadas à IA por dia, somando todos os tutores (protege a cota grátis, já que qualquer pessoa pode criar conta) | 60 |
| `TRIAGEM_PROXY` | Só se o PythonAnywhere grátis não conseguir sair para a internet | vazio |

Para usar localmente: copie `.env.example` para `.env` e preencha. O `.env` está no `.gitignore`. Para conferir se a chave funciona: `python tools/testar_gemini.py`. Os testes automáticos ignoram o `.env` (variável `UNATOPPET_SEM_ENV=1`), então nunca gastam a cota da IA.

**Privacidade:** ao serviço de IA vão apenas espécie, porte, sexo, idade, sintomas e a foto opcional. Nomes, números (telefone, CPF) e e-mails digitados no texto são removidos antes do envio. No plano gratuito do Gemini, os dados podem ser usados pelo Google para melhorar os produtos dele (confira os termos atuais); o app avisa o tutor.

**Limitações:** não foi testado com o serviço real do Gemini (sem chave nos testes; a chamada foi validada com respostas simuladas). Não há revisão veterinária das regras e dos textos. É um apoio à decisão, não um diagnóstico.

Publicação e checklist: [`docs/publicacao-pythonanywhere.md`](docs/publicacao-pythonanywhere.md).

## Identidade visual

Logo e cores vêm da arte "Una Top Pet" (ardósia `#394951` + verde-limão `#B6CA45`), com patinhas transparentes de fundo.
- `static/img/`: logo principal (cachorro, gato e nome), ícone e favicon usados nas telas; `patas.svg` e `patas-canto.svg` são as texturas de fundo.
- `static/css/marca.css`: estilos da marca (fundo de patinhas, nome em texto, frase da logo).
- `docs/logo/`: versões em alta resolução (`logo-completa.png` com a frase, `logo-com-banco.png` com o ícone do banco de dados) para o GitBook e apresentações.
- Para trocar a logo, substitua `static/img/logo-principal.png` mantendo o nome do arquivo.

## Segurança e administração (fase 1)

- **Horário de Brasília:** todas as datas geradas pelo sistema (log, notificações, regra de "não agendar no passado") usam `America/Sao_Paulo`, mesmo que o servidor esteja em UTC. O relógio único está em `regras.agora()`.
- **Minha conta / Usuários:** o admin troca a própria senha (mínimo 8 caracteres) e cria, redefine e exclui outros usuários. O painel avisa enquanto a senha padrão `admin123` estiver em uso. Não é possível excluir a si mesmo nem o último administrador ativo.
- **Limite de tentativas de login:** 5 senhas erradas seguidas para o mesmo login/e-mail em 10 minutos bloqueiam novas tentativas por alguns minutos (admin e tutor). Um login correto zera a contagem. Limitação: quem digitar de propósito o login de outra pessoa pode bloqueá-la temporariamente.

## Ferramentas e documentos

| Arquivo | Para quê |
|---------|----------|
| `tools/gerar_der_mermaid.py` | Gera o DER (`docs/DER-v<versão>.md`) a partir do banco real: `python tools/gerar_der_mermaid.py --salvar` |
| `tools/gerar_der_imagem.py` | Gera o DER em imagem (`docs/DER-v4.png` e `.svg`), destacando o que é novo. Precisa do Graphviz instalado |
| `tools/testar_gemini.py` | Testa a chave do `.env` com o Gemini: `python tools/testar_gemini.py` (ou `--modelos` para listar os modelos da sua chave). Mostra o motivo se falhar |
| `tools/carregar_dados_demo.py` | Carrega dados fictícios para a demonstração (opcional, repetível). Tutores `@example.com`, senha `123456`. **Altera o `.db`: não faça commit dele depois.** |
| `docs/DER-v4.png` / `.svg` / `.md` | DER atualizado, incluindo `Triagem_IA`: imagem com o que mudou destacado e versão em Mermaid |
| `docs/mudancas-e-gitbook.md` | Resumo das mudanças do projeto e o que ajustar no GitBook, com textos prontos |
| `docs/uso-de-ia.md` | Declaração de uso de IA. **Tem campos [PREENCHER] para o grupo completar** |
| `docs/publicacao-pythonanywhere.md` | Como atualizar o site, ligar a IA e checklist do dia anterior à apresentação |
| `specs/`, `.specify/` | Especificações (estilo Spec Kit) das próximas etapas |

## Backup e testes

- Admin → **Baixar backup do banco** gera uma cópia consistente do SQLite.
- `python tests/test_crud.py` (CRUD, regras de agenda, API do tutor), `python tests/test_correcoes.py` (fuso, conta e usuários, limite de login, DER e dados de demonstração) e `python tests/test_triagem.py` (triagem: regras, IA simulada, privacidade, limites e revisão no admin) rodam sobre uma cópia temporária do banco (não alteram o seu) e não usam a internet.
- `tests/ui/smoke_tutor.js`: teste do app do tutor em navegador simulado (precisa de Node.js; instruções no começo do arquivo).
