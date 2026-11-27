# Constituição do projeto UnaTopPet

Princípios que valem para **toda** mudança no projeto, feita por pessoa ou por IA.

## I. Não quebrar o que funciona
Os testes (`python tests/test_crud.py`) precisam continuar 100% verdes depois de cada tarefa. Toda regra nova ganha um teste novo. Uma tarefa só termina quando o teste dela passa.

## II. Banco primeiro e de forma incremental
- Mudança de esquema só por script numerado (`script_migracao_vN.sql`), controlado por `PRAGMA user_version`, que roda uma única vez e depois de um backup.
- Sem `DELETE` físico: exclusão é lógica (`Ativo = 0`).
- Chaves, campos únicos e obrigatórios ficam **no banco**, não só no código (RNF01 e RNF02).

## III. IA é apoio, nunca diagnóstico
- Toda saída de IA mostra um aviso fixo e orienta a procurar um veterinário.
- A IA não indica medicamento nem dose.
- Sinais de emergência são tratados por **regras fixas no código**, que prevalecem sobre a IA. A IA nunca rebaixa uma emergência.

## IV. Privacidade mínima
Para o serviço de IA externo vão só: espécie, idade, porte, sexo, sintomas e, se o tutor quiser, uma foto. **Nunca** nome, CPF, telefone, e-mail ou endereço. Fotos não são gravadas no banco.

## V. Custo zero ou mínimo
Usar camada gratuita. Ter limite de uso por tutor por dia. Se a IA falhar ou a cota acabar, o sistema continua funcionando com uma mensagem clara (nunca erro 500).

## VI. Segredos fora do Git
Chaves de API e `SECRET_KEY` ficam em variáveis de ambiente. Nada disso entra no repositório (ele é público).

## VII. Simples e documentado
Python, Flask e SQLite. Nada de framework novo sem necessidade. Código e documentação em português (RNF03 e RNF06).

## VIII. Transparência no uso de IA
O uso de IA no desenvolvimento e dentro do produto é registrado em `docs/uso-de-ia.md`.

## Governança
Mudar esta constituição exige aprovação do grupo.

**Versão** 1.0.0 · **Ratificada em** 2026-11-20
