# Publicar e atualizar no PythonAnywhere (com a triagem por IA)

## 1. Atualizar o site com a nova versão
No console **Bash** do PythonAnywhere:
```
cd ~/Una-Top-Pet
git pull
```
Depois, na aba **Web**, clique em **Reload**.

Na primeira vez com esta versão, o sistema migra o banco da versão 3 para a 4 sozinho (cria a tabela `Triagem_IA`) e guarda uma cópia de segurança em `Database/clinica_veterinaria_backup_v3.db`. Os dados existentes são preservados.

## 2. Ligar a IA (chave do Gemini)
1. Crie a chave gratuita no **Google AI Studio** (aistudio.google.com). **Não** coloque a chave no GitHub nem mostre em tela de projeção.
2. No console Bash, crie o arquivo `.env` dentro da pasta do projeto:
   ```
   cd ~/Una-Top-Pet
   nano .env
   ```
   Conteúdo (uma linha):
   ```
   GEMINI_API_KEY=cole-a-chave-aqui
   ```
   Salve (Ctrl+O, Enter) e saia (Ctrl+X). O `.env` está no `.gitignore` e nunca vai para o GitHub.
3. Teste a ligação no próprio console: `python tools/testar_gemini.py`. Deve imprimir "FUNCIONOU!" e a resposta do Gemini. Se falhar, a mensagem explica o motivo (rode também com `--modelos` para ver os modelos que a sua chave aceita).
4. Clique em **Reload** na aba Web.
5. Entre no app do tutor → aba **IA Vet**. Sem chave aparece o aviso laranja de **SIMULAÇÃO**; com a chave, aparece o aviso de privacidade (cinza).

Variáveis opcionais (no mesmo `.env`; veja `.env.example`): `TRIAGEM_MODELO`, `TRIAGEM_LIMITE_DIARIO`, `TRIAGEM_LIMITE_GLOBAL_DIARIO`, `TRIAGEM_PROXY`.

**Modelo:** o padrão do sistema é `gemini-3.8-flash`. Se a sua chave não tiver acesso a esse modelo, ajuste `TRIAGEM_MODELO` para um modelo listado no Google AI Studio.

**Privacidade:** pelos termos do Google, no plano gratuito os dados enviados podem ser usados para melhorar os produtos deles (confira os termos atuais). Por isso o sistema envia só espécie, porte, sexo, idade, sintomas e a foto opcional, sempre sem nome, CPF, telefone, e-mail ou endereço, e o aplicativo avisa o tutor.

## 3. Se a IA não responder
O sistema nunca mostra erro ao tutor: devolve "Não avaliada" com orientação padrão (e emergências continuam sendo detectadas pelas regras fixas). Para descobrir o motivo, abra o **Error log** na aba Web e procure a linha `Triagem sem IA: ...`:

| Mensagem | Causa provável |
|----------|----------------|
| `o serviço de IA recusou o pedido (HTTP 400)` ou `(HTTP 403)` / `(HTTP 401)` | chave errada ou modelo errado/indisponível no seu plano |
| `limite de uso do serviço de IA atingido` | cota do plano gratuito esgotada (espere ou reduza o uso) |
| `não foi possível falar com o serviço de IA` | o PythonAnywhere grátis não conseguiu sair para a internet: tente colocar `TRIAGEM_PROXY=http://proxy.server:3128` no `.env` |
| `a IA não respondeu no formato combinado` | a IA devolveu texto fora do JSON; tente de novo ou troque o modelo |

> **Aviso honesto:** a chamada ao Gemini foi testada aqui com respostas simuladas, não com o serviço real (não havia chave). O primeiro teste real é o seu: faça uma triagem de rotina logo depois de configurar a chave.

## 4. Checklist do dia anterior à apresentação
1. O site abre em `https://SEUUSUARIO.pythonanywhere.com/` e o admin em `/admin`.
2. A senha do admin não é mais a padrão (o painel não mostra o aviso laranja).
3. Tutor de exemplo entra no app. Se quiser dados mais completos, rode uma vez `python tools/carregar_dados_demo.py` (não faça commit do `.db`).
4. Aba **IA Vet**: aparece o aviso de privacidade (modo real) e não o de SIMULAÇÃO.
5. Faça uma triagem de **rotina** (ex.: "coçando a orelha"): deve vir com urgência de rotina e o botão "Agendar consulta".
6. Faça uma triagem de **emergência** (ex.: "teve uma convulsão"): deve vir vermelha, sem botão de agendar, e **sem depender da IA**.
7. No admin → **Triagens (IA)**: as duas aparecem; abra uma e marque como revisada.
8. Teste a falha: apague o conteúdo do `.env`, dê Reload e faça uma triagem. Deve aparecer o aviso de SIMULAÇÃO, sem erro. Depois **coloque a chave de volta e dê Reload**.
9. Confira o **Error log** (sem erros novos) e baixe um backup pelo admin.
10. Veja na aba **Web** até quando o app grátis fica ativo e anote a data.
11. Lembre: são **5 triagens por tutor por dia** (e 60 chamadas à IA por dia no total). Para a apresentação, use tutores diferentes ou aumente `TRIAGEM_LIMITE_DIARIO`.
