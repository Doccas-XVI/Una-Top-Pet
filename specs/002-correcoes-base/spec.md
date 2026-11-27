# Especificação: Correções e melhorias da base (CRUD)

**Status:** rascunho para aprovação do grupo · **Data:** 2026-11-20

## Contexto
Revisão do sistema entregue (CRUD, admin, app do tutor, notificação). Os 127 testes passam, mas há lacunas de qualidade e de entrega.

## Prioridade 1 — antes da apresentação
| ID | Problema | Resultado esperado |
|----|----------|--------------------|
| **C-01** | **Fuso horário.** O servidor pode estar em UTC; "agendar no passado", log e hora das notificações podem errar por 3 h | Todas as datas geradas pelo sistema usam o horário de Brasília (`America/Sao_Paulo`) |
| **C-02** | **Senha do admin só muda pelo console** e não há como criar outros usuários | Tela "Minha conta" (trocar senha) e "Usuários" (criar, inativar, redefinir senha) |
| **C-03** | **DER desatualizado** (faltam `Ativo`, `Senha_hash` e 4 tabelas) | `docs/DER-v3.md` (diagrama Mermaid) refletindo o banco real, incluindo `Triagem_IA` depois da migração v4 |
| **C-04** | **Uso de IA não documentado** | `docs/uso-de-ia.md`: onde a IA foi usada no desenvolvimento e no produto, com limites |
| **C-05** | **Dados de exemplo pobres** | Script opcional `tools/carregar_dados_demo.py` (em Python, para gerar hash de senha e datas válidas) com mais clientes, animais, serviços, profissionais habilitados, agendamentos e histórico |
| **C-06** | **Login sem limite de tentativas** | Bloqueio temporário após 5 erros seguidos (admin e tutor) |

## Prioridade 2 — melhorias de uso
| ID | Item | Resultado esperado |
|----|------|--------------------|
| **M-01** | Tutor só cancela agendamento | Tutor também **reagenda** (com as mesmas regras do RF06) |
| **M-02** | Tutor não edita os próprios dados | Tela "Meu perfil" (nome, telefone, endereço, senha) |
| **M-03** | Tutor não vê avisos antigos | Lista de avisos recebidos no app |
| **M-04** | Horário fixo no código | Tabela `Bloqueio_Agenda` (feriado, férias, evento) respeitada pela validação |
| **M-05** | Mesmo animal pode ter dois serviços ao mesmo tempo | Validação impede a sobreposição por animal |
| **M-06** | Listas sem paginação | Paginação de 20 por página nas listas do admin |
| **M-07** | Sem aviso de privacidade | Texto de consentimento (LGPD) no cadastro do tutor, com data do aceite gravada |

## Prioridade 3 — se sobrar tempo
| ID | Item |
|----|------|
| **O-01** | Controle de vacinas com data da próxima dose e aviso ao tutor |
| **O-02** | Relatórios (atendimentos por profissional, serviços mais usados) |
| **O-03** | Upload real de anexos de exame |

## Fora do escopo
Pagamento, nota fiscal, integração com e-mail ou SMS, recuperação de senha por e-mail (a clínica redefine a senha pelo admin).

## Critérios de sucesso
- **SC-101** Um agendamento "para daqui a 1 hora" feito às 21h de Brasília é aceito e um "para 1 hora atrás" é recusado, qualquer que seja o fuso do servidor.
- **SC-102** O admin troca a própria senha sem usar console.
- **SC-103** O DER bate com `.schema` do banco real.
- **SC-104** Depois de 5 senhas erradas, o login responde "tente novamente em alguns minutos".
- **SC-105** A suíte de testes continua verde.
