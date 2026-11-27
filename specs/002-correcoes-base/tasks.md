# Tarefas: Correções e melhorias da base

`[P]` = pode ser feita em paralelo. Cada tarefa termina com a suíte de testes verde.

## Prioridade 1
- [x] **T101** (C-01) Função única `agora()` com `zoneinfo.ZoneInfo("America/Sao_Paulo")` em `regras.py`; trocar todos os `datetime.now()` e os `datetime('now','localtime')` do SQL.
  *Pronto quando:* teste simula servidor em UTC e as regras de passado/futuro seguem o horário de Brasília.
- [x] **T102** (C-02) Telas "Minha conta" e "Usuários" no admin, com log RF11.
  *Pronto quando:* trocar senha exige a senha atual; não é possível inativar o último admin ativo.
- [x] **T103** (C-06) [P] Limite de tentativas de login (admin e `/api/login`).
- [x] **T104** (C-03) [P] `docs/DER-v<versão>.md` em Mermaid (hoje `DER-v4.md`, com a `Triagem_IA`), gerado a partir do `.schema` real.
- [x] **T105** (C-04) [P] `docs/uso-de-ia.md`.
- [x] **T106** (C-05) [P] `tools/carregar_dados_demo.py` (opcional, idempotente). *Feito em Python, e não em SQL: o script precisa gerar hash de senha e datas em dias úteis dentro das regras da agenda.*

## Prioridade 2
- [ ] **T201** (M-01) Reagendar pelo tutor.
- [ ] **T202** (M-02) Meu perfil no app.
- [ ] **T203** (M-03) [P] Avisos antigos no app.
- [ ] **T204** (M-04) [P] Migração com `Bloqueio_Agenda` + tela no admin + regra em `validar_agendamento`.
- [ ] **T205** (M-05) [P] Regra de sobreposição por animal.
- [ ] **T206** (M-06) [P] Paginação nas listas do admin.
- [ ] **T207** (M-07) Consentimento LGPD no cadastro (coluna com data do aceite).

## Prioridade 3
- [ ] **T301** (O-01) Vacinas e lembretes.
- [ ] **T302** (O-02) Relatórios.
- [ ] **T303** (O-03) Upload de anexos.

## Ordem sugerida
T101 → T102 → T103 → T104 ∥ T105 ∥ T106 → (migrações novas agrupadas na v4/v5, junto com a Triagem) → T201…T207
