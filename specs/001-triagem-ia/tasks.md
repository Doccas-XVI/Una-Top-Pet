# Tarefas: Triagem veterinária assistida por IA

Cada tarefa é pequena, tem um "pronto quando" e termina com a suíte de testes verde. `[P]` = pode ser feita em paralelo com outra `[P]`.

## Fase 0 — Decisões (grupo)
- [ ] **T001** Aprovar `spec.md` e responder os 4 pontos "a decidir" (provedor, foto, limite, lista de emergências).
  *Pronto quando:* decisões anotadas no fim do `spec.md`.
- [ ] **T002** Criar a chave de API gratuita no provedor escolhido (Google AI Studio, no caso do Gemini) e **não** colocá-la no GitHub.
  *Pronto quando:* chave guardada só em variável de ambiente.

## Fase A — Fundação
- [x] **T010** Migração v4: tabela `Triagem_IA`, índices e `VERSAO_ESQUEMA = 4`.
  *Pronto quando:* banco novo e banco já em uso migram sem perder dados; rodar duas vezes não altera nada.
- [x] **T011** [P] `triagem_regras.py` com a lista de emergências e `avaliar_regras()`.
  *Pronto quando:* teste cobre cada categoria (respiração, convulsão, sangramento, intoxicação, trauma, abdômen distendido, não urina, etc.) e textos com e sem acento.
- [x] **T012** [P] `triagem_ia.py`: interface de provedor, `Simulado`, `Gemini`, validação do JSON, timeout, `IndisponivelError`.
  *Pronto quando:* testes com provedor falso cobrem resposta válida, JSON inválido, timeout e 429.

## Fase B — Backend
- [x] **T020** `POST /api/triagem`: valida pet e campos, aplica limite diário, roda regras, chama a IA, combina urgências, grava em `Triagem_IA`.
  *Pronto quando:* emergência por regra funciona **sem** chamar a IA; falha da IA devolve "Não avaliada" (nunca 500); pet de outro tutor = 404.
- [x] **T021** `GET /api/triagens` (histórico do tutor).
- [x] **T022** Admin: lista com filtros, detalhe e revisão (com log RF11).
  *Pronto quando:* revisão grava usuário e data em `Log_alteracao`.
- [x] **T023** Teste de privacidade: o pedido ao provedor não contém nome, CPF, telefone, e-mail nem endereço.

## Fase C — Interface
- [x] **T030** Aba **IA Vet** nova: formulário, perguntas rápidas, foto com redução no navegador, aviso de que os dados vão a um serviço de IA, resultado com cor por urgência, aviso fixo.
- [x] **T031** Histórico de triagens por pet no app.
- [x] **T032** Botão "Agendar consulta" a partir do resultado (US6).
- [x] **T033** [P] Menu **Triagens** no admin e contador de pendentes no painel.

## Fase D — Entrega
- [x] **T040** Teste ponta a ponta no navegador simulado (jsdom) + suíte completa.
- [x] **T041** `docs/uso-de-ia.md`, README e DER atualizados.
- [ ] **T042** Configurar a chave no PythonAnywhere (arquivo `.env`), recarregar e rodar o roteiro de teste do dia anterior à apresentação.
  *Pronto quando:* triagem real funciona no site publicado e o modo de falha foi testado (chave removida de propósito).
  *Roteiro pronto em `docs/publicacao-pythonanywhere.md`; falta o grupo executar com a chave real.*

## Ordem sugerida
T001 → T002 → T010 → T011 ∥ T012 → T020 → T023 → T021 → T022 → T030 → T031 → T033 → T032 → T040 → T041 → T042
