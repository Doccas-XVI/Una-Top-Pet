# Especificação: Triagem veterinária assistida por IA

**Status:** implementado (fase 2), decisões abaixo a confirmar pelo grupo · **Data:** 2026-11-20

## Problema
Tutores muitas vezes não sabem se o sintoma do pet exige ir à clínica agora. Hoje a aba **IA Vet** é uma simulação: mostra sempre o mesmo texto, não depende do que o tutor informa e não registra nada.

## Objetivo
O tutor descreve os sintomas (e, se quiser, envia uma foto) e recebe uma **orientação preliminar com nível de urgência**. O resultado fica registrado no banco e visível para a clínica.

## Fora do escopo
Diagnóstico · indicação de medicamentos ou doses · conversa contínua (chat) · substituir consulta · análise de exames e radiografias · fotos de pessoas.

## Histórias de usuário

**US1 (P1) — Triagem por texto.** Como tutor, escolho um pet, descrevo os sintomas e respondo perguntas rápidas, para saber o quanto é urgente.
*Aceite:* vejo urgência (**Emergência**, **Prioritária** ou **Rotina**), motivo, o que observar, cuidados seguros em casa e o aviso fixo.

**US2 (P1) — Emergência por regra.** Se a descrição ou as respostas contêm um sinal de emergência da lista fixa, o resultado é **Emergência** mesmo que a IA discorde ou esteja fora do ar.
*Aceite:* a tela mostra "procure a clínica agora" em menos de 3 s, sem depender de rede.

**US3 (P2) — Foto opcional.** Posso anexar uma foto para a IA considerar.
*Aceite:* foto reduzida no navegador; nada é gravado no banco.

**US4 (P2) — Histórico.** Vejo minhas triagens anteriores, por pet.

**US5 (P2) — Painel da clínica.** Como funcionário, vejo as triagens recebidas, filtro por urgência, status, data e animal, abro o detalhe e marco como **revisada** com uma observação.
*Aceite:* a revisão grava usuário e data no log (RF11).

**US6 (P3) — Agendar a partir do resultado.** Um botão "Agendar consulta" abre o agendamento com o pet já escolhido.

## Requisitos funcionais
- **FR-001** O tutor só faz triagem de pets ativos dele.
- **FR-002** Entradas: pet (obrigatório); sintomas (obrigatório, 10 a 1000 caracteres); duração (hoje / 1 a 3 dias / mais de 3 dias); perguntas rápidas sim/não (come normalmente, bebe água, está ativo, teve vômito ou diarreia); foto opcional (JPEG ou PNG).
- **FR-003** Regras de emergência locais (lista versionada em `triagem_regras.py`) rodam **antes** da IA.
- **FR-004** A resposta da IA deve ser JSON no formato combinado e é validada. Se vier inválida ou a IA não responder, a urgência fica **Não avaliada**, com orientação genérica ("se piorar ou persistir, procure a clínica; em emergência, ligue agora").
- **FR-005** Urgência final = a **mais grave** entre a regra local e a IA.
- **FR-006** Todo resultado mostra o aviso fixo.
- **FR-007** Limite de 5 triagens por tutor por dia (configurável).
- **FR-008** Cada triagem é gravada em `Triagem_IA` (sem a foto).
- **FR-009** Ao serviço de IA vão apenas os dados permitidos na Constituição (princípio IV).
- **FR-010** Admin: listar, filtrar, ver detalhe e marcar como revisada (com observação).
- **FR-011** Revisões e demais alterações entram no `Log_alteracao`.
- **FR-012** Sem chave configurada, o sistema usa o **modo simulado**, e isso fica explícito na tela ("SIMULAÇÃO") e no banco (`origem`).

## Requisitos não funcionais
- **NFR-001** Timeout de 20 s na chamada à IA.
- **NFR-002** Nenhuma falha da IA pode virar erro 500.
- **NFR-003** Custo zero na demonstração.
- **NFR-004** Chave só em variável de ambiente.
- **NFR-005** Testes automáticos com provedor de IA falso (sem internet).

## Entidade: `Triagem_IA`
`ID_Triagem` · `ID_Animal` · `ID_Cliente` · `Data_Hora` · `Sintomas` · `Duracao` · `Respostas` (JSON) · `Tem_Foto` (0/1) · `Urgencia_Regra` · `Urgencia_IA` · `Urgencia_Final` · `Resultado` (JSON) · `Origem` (`gemini`, `simulado`, `regra`) · `Status` (`Pendente`, `Revisada`) · `Observacao_Clinica` · `Revisada_Por` · `Revisada_Em`.

## Casos de borda
Limite ou cota do provedor (429) · timeout · resposta fora do formato · foto corrompida ou grande demais · texto vazio ou repetido · tentativa de "ignorar as instruções" no texto (o texto do tutor é tratado como **dado**, e a saída é validada) · pet de outro tutor · pet inativo · espécie exótica · IA fora do ar durante a demonstração.

## Critérios de sucesso
- **SC-001** 100% dos casos da lista de emergência de teste resultam em Emergência sem chamar a IA.
- **SC-002** Nenhuma resposta aparece sem o aviso fixo.
- **SC-003** Com a IA fora do ar, a tela responde em menos de 3 s.
- **SC-004** Teste automático prova que o pedido à IA não contém nome, CPF, telefone, e-mail nem endereço.
- **SC-005** Custo da demonstração: R$ 0.

## Pontos a decidir antes do plano
1. **Provedor de IA:** recomendação = Gemini (camada gratuita, aceita imagem); alternativa = Groq.
2. **Guardar a foto?** Padrão: não.
3. **Limite diário por tutor:** padrão 5.
4. **Lista de sinais de emergência:** validar com um veterinário de verdade, se possível.

## Decisões adotadas na implementação (a confirmar pelo grupo)
1. **Provedor:** Gemini (plano gratuito), por trás de uma interface; sem chave, modo simulado.
2. **Foto:** não é gravada (só o indicador `Tem_Foto`).
3. **Limite diário:** 5 triagens por tutor; acrescentado um limite global de 60 chamadas à IA por dia (qualquer pessoa pode criar conta e gastar a cota gratuita).
4. **Lista de emergências:** inicial, feita para errar para o lado da cautela; **falta revisão de um veterinário**.
5. As 4 perguntas rápidas são obrigatórias. Os valores de urgência são gravados sem acento (`emergencia`, `prioritaria`, `rotina`, `nao_avaliada`).
