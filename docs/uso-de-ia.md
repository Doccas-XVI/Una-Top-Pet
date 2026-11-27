# Uso de Inteligência Artificial no projeto UnaTopPet

> Documento para transparência acadêmica. Os campos marcados com **[PREENCHER]** devem ser completados pelo grupo antes da entrega: só vocês sabem o que foi revisado, alterado ou decidido por pessoas.

## 1. Ferramentas de IA utilizadas

| Ferramenta | Para quê | Observação |
|------------|----------|------------|
| Claude (Anthropic), em chat | Escrever o código do CRUD, da área administrativa, da API do tutor, da migração do banco, dos testes e da documentação; orientar a publicação no PythonAnywhere | Gerou o código a partir dos requisitos (`requisitos-do-sistema.md`), do DER/SQL e do protótipo HTML fornecidos pelo grupo |
| ChatGPT (OpenAI) | Sugestão de usar o GitHub Spec Kit e de planejar a triagem por IA em etapas | Apenas ideia e planejamento; **[PREENCHER]** se houve outro uso |
| **[PREENCHER]** | Outras ferramentas, se houver | |

## 2. Onde a IA foi usada no desenvolvimento

| Parte do projeto | O que a IA fez | O que foi verificado |
|------------------|----------------|----------------------|
| CRUD de clientes, animais, profissionais, serviços, agendamentos e histórico | Escreveu rotas, telas e validações | Testes automáticos (`python tests/test_crud.py`) cobrem cadastro, edição, exclusão lógica, regras de agenda, status e histórico |
| Migração do banco (`script_migracao_v3.sql`) | Criou colunas `Ativo` e `Senha_hash`, triggers de status e as tabelas `Profissional_Servico`, `Usuario_admin`, `Log_alteracao` e `Notificacao` | Teste confirma que migrar duas vezes não altera nada e que o `DELETE` físico continua bloqueado |
| Regras de agendamento (RF06) | Escreveu a verificação de horário, conflito e serviço habilitado | Testes de conflito, horário de funcionamento, domingo, data passada e profissional não habilitado |
| Notificação "pronto para buscar" | Implementou o aviso no app e o atalho de WhatsApp | Testado no admin e na API do tutor |
| Fuso horário, limite de tentativas de login, troca de senha e usuários do admin | Implementou e escreveu os testes | `python tests/test_correcoes.py` |
| Triagem com IA (regras de emergência, integração com o Gemini, tela do app, painel de revisão, migração v4) | Escreveu o código e os testes | `python tests/test_triagem.py` (124 verificações, sem internet) e teste do app em navegador simulado. **A chamada ao Gemini real ainda não foi testada com chave** |
| DER em Mermaid | Gerado por script a partir do banco real | Sintaxe do diagrama validada com o Mermaid |
| Documentação e especificações (`README.md`, `docs/`, `specs/`) | Redigiu | **[PREENCHER]** quem revisou |

**Revisão humana:** **[PREENCHER]** (quem do grupo leu e entendeu cada parte, e o que foi alterado à mão).

## 3. Onde a IA NÃO foi usada

**[PREENCHER]** Ex.: modelagem do banco (DER e script inicial), definição dos requisitos, escolha das telas do protótipo, decisões de negócio.

## 4. IA dentro do produto (o que o sistema faz)

A aba **IA Vet** do aplicativo do tutor faz uma **triagem preliminar** de urgência a partir dos sintomas descritos (e de uma foto opcional):

- **Regras fixas primeiro:** sinais de emergência (convulsão, falta de ar, envenenamento etc.) são detectados por regras escritas no código, sem usar IA. A lista é inicial e **ainda não foi revisada por um veterinário** (**[PREENCHER]** quando for).
- **IA depois:** o texto é enviado ao modelo **Gemini (Google)**, que devolve urgência, resumo e cuidados em formato fixo. A resposta é validada; se vier fora do formato ou a IA falhar, o sistema mostra "Não avaliada" com orientação padrão.
- **A IA nunca rebaixa uma emergência:** a urgência final é a mais grave entre a regra e a IA.
- **Limites do que a IA pode fazer:** não diagnostica, não indica medicamentos ou doses, sempre recomenda procurar o veterinário e todo resultado mostra um aviso fixo.
- **Privacidade:** ao serviço de IA vão só espécie, porte, sexo, idade, sintomas e a foto opcional. Nome, telefone, CPF e e-mail são removidos do texto antes do envio. A foto não é guardada no banco. No plano gratuito do Gemini os dados podem ser usados pelo Google para melhorar produtos (conferir os termos atuais); o aplicativo avisa o tutor.
- **Revisão humana:** cada triagem fica registrada em `Triagem_IA` e a clínica a revisa em Admin → Triagens (IA).
- **Sem chave de API** o sistema roda em **modo SIMULAÇÃO**, claramente marcado na tela e no banco: o resultado é fictício, mas as regras de emergência continuam valendo.

## 5. Riscos e limites conhecidos

- Código gerado por IA pode ter erros que os testes não cobrem; os testes automáticos existem justamente para reduzir esse risco, mas não o eliminam.
- Não houve teste com usuários reais nem revisão por veterinário das regras e textos de saúde.
- A integração com o Gemini foi testada com respostas simuladas; o teste com o serviço real depende da chave do grupo.
- Uma IA pode errar. Por isso a triagem é um apoio à decisão e não substitui o veterinário.
- Os dados de exemplo são fictícios.
- Senhas de demonstração (`admin123`, `123456`) existem só para a apresentação e devem ser trocadas.

## 6. Como verificar o trabalho

```
python tests/test_crud.py
python tests/test_correcoes.py
python tests/test_triagem.py
```

## 7. Declaração do grupo

Declaramos que as informações acima descrevem o uso de IA neste trabalho.
**[PREENCHER]** nomes · data
