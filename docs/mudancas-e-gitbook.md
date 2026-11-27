# Mudanças principais do projeto e o que ajustar no GitBook

> Comparei com a página **"Descrição da Proposta (Rascunho)"** do GitBook (a única que consegui abrir). Se houver outras páginas no menu, confira também.

## 1. Banco de dados: do original ao atual
DER com tudo destacado: `docs/DER-v4.png` (ou `.svg`). Azul = original, laranja = novo na v3, roxo = novo na v4, amarelo com ★ = coluna nova.

| Versão | O que entrou |
|--------|--------------|
| **Original (v2)** | `Cliente`, `Animal`, `Profissional`, `Servico`, `Agendamento`, `Historico_saude`, `Anexo_midia` |
| **v3** | Colunas `Ativo` (Cliente, Animal, Profissional, Servico, Historico_saude) e `Senha_hash` (Cliente). Tabelas novas: `Profissional_Servico` (quem faz qual serviço), `Usuario_admin` (funcionários), `Log_alteracao` (quem mudou o quê e quando), `Notificacao` (aviso "pet pronto para buscar"). Status do agendamento passou a ser Agendado, Realizado ou Cancelado (validado por trigger). E-mail do cliente único |
| **v4** | `Triagem_IA`: cada triagem feita pelo tutor, com urgência da regra fixa, da IA e final, resultado, origem (gemini, simulado ou regra) e a revisão da clínica. A foto não é guardada |

Regras que continuam valendo: nada é apagado de verdade (exclusão lógica com `Ativo = 0`), `DELETE` bloqueado por trigger, e o animal precisa pertencer ao cliente (chave composta).

## 2. O que o sistema faz hoje
- **Cadastros completos (CRUD):** clientes, animais, profissionais, serviços, agendamentos e histórico de saúde, com validações e exclusão lógica.
- **Área administrativa** (`/admin`): login, painel, usuários, log de alterações, backup do banco, notificações e revisão de triagens.
- **Aplicativo do tutor** (`/`): pets, agenda, histórico de saúde, avisos e triagem com IA.
- **Agenda inteligente:** confere horário de funcionamento, conflito de horário, profissional habilitado no serviço e fuso de Brasília.
- **Segurança:** senhas com hash, proteção contra CSRF, limite de tentativas de login, usuário inativado perde o acesso na hora.
- **Triagem com IA:** regras fixas de emergência primeiro, depois Gemini; a IA nunca rebaixa uma emergência; modo simulação sem chave.
- **Publicado** no PythonAnywhere; **testes automáticos** (CRUD, correções, triagem e interface).

## 3. GitBook: o que mudar
| No GitBook hoje | No projeto agora | O que fazer |
|-----------------|------------------|-------------|
| Título com **(Rascunho)** e texto de "proposta preliminar" | Sistema pronto | Trocar para a versão final e passar os verbos para o presente ("o sistema permite…") |
| Banco: **MySQL** | **SQLite** (arquivo único, sem servidor) | **Corrigir.** Explicar a escolha: simples para projeto acadêmico, sem instalar servidor, mantém tabelas, chaves e SQL |
| Linguagem: **Python** | Python com **Flask**, HTML/JavaScript e Tailwind | Citar o framework e que existem duas telas: admin (computador) e app do tutor (celular) |
| Usuários: recepcionistas, veterinários, administrativos, gestão | Também o **tutor (cliente)** usa o sistema pelo aplicativo | Acrescentar o tutor como usuário |
| Entidades: Cliente, Animal, Profissional, Serviço, Agendamento, **Atendimento** | No banco, "Atendimento" é `Historico_saude` (com `Anexo_midia`). Há 5 tabelas novas | Renomear/explicar e listar as novas tabelas (ou apontar para o DER) |
| Funcionalidades: cadastros, agendamento, histórico, pesquisa | Além disso: status do agendamento, notificação "pronto para buscar", área administrativa, log, backup, **triagem com IA** | Acrescentar |
| **IA:** "apoio durante o desenvolvimento" | Além do apoio no desenvolvimento, há **IA dentro do produto** (triagem) | Reescrever a seção (texto sugerido abaixo) |
| "Todo conteúdo produzido com IA será analisado, testado e validado pelo grupo" | O código foi gerado com apoio do Claude e coberto por testes automáticos | Só mantenha a frase se o grupo realmente revisou; descreva o que foi revisado |
| Entidade "Atendimento" sem detalhe de dados | Existe DER, scripts SQL e requisitos no repositório | Incluir o **DER**, o dicionário de dados e os scripts SQL |

**Seções que valem criar** (pelo que vi, não existem na página da proposta): Requisitos funcionais e não funcionais · DER (imagem) e dicionário de dados · Arquitetura (Flask + SQLite + app do tutor + IA) · Como instalar e rodar · Segurança e LGPD · Testes · Publicação · Limitações e trabalhos futuros.

## 4. Textos prontos (ajuste antes de colar)

**Tecnologia e Banco de Dados**
> O Pets Una foi desenvolvido em Python, com o framework Flask, e interface em HTML e JavaScript. Para o armazenamento foi utilizado o SQLite, um sistema gerenciador de banco de dados relacional que guarda tudo em um único arquivo, sem necessidade de servidor, e que permite trabalhar com tabelas, chaves primárias e estrangeiras, restrições e consultas SQL. O banco possui 12 tabelas, e o DER completo está nesta documentação. O sistema foi publicado na plataforma PythonAnywhere.

**Utilização da Inteligência Artificial**
> A Inteligência Artificial foi utilizada de duas formas. **No desenvolvimento:** o assistente Claude (Anthropic) apoiou a escrita do código, dos testes e da documentação a partir dos requisitos e do protótipo do grupo. O conteúdo foi verificado por testes automáticos e **[PREENCHER: o que o grupo revisou e alterou]**. **No produto:** a aba IA Vet faz uma triagem preliminar de urgência a partir dos sintomas descritos pelo tutor. Regras fixas detectam emergências sem depender da IA; depois o modelo Gemini (Google) analisa o texto e a foto opcional. A IA não diagnostica, não indica medicamentos, nunca rebaixa uma emergência e todo resultado traz um aviso e recomenda procurar o veterinário. Nomes, telefones, CPF e e-mails são removidos antes do envio, a foto não é guardada, e cada triagem é revisada pela clínica no painel administrativo.

## 5. Pendências do grupo (antes de fechar o GitBook)
1. Preencher os campos `[PREENCHER]` de `docs/uso-de-ia.md` e do texto acima.
2. Pedir a um veterinário que revise a lista de emergências da triagem.
3. Confirmar que a triagem funciona com a chave real do Gemini (`python tools/testar_gemini.py`).
