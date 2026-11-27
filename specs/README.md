# Pacote de especificações (estilo Spec Kit) — UnaTopPet

Copie estas pastas para a **raiz do repositório** `Una-Top-Pet`:

```
.specify/memory/constitution.md      princípios do projeto
specs/001-triagem-ia/                spec.md, plan.md, tasks.md   (triagem com IA)
specs/002-correcoes-base/            spec.md, tasks.md            (correções e melhorias)
```

## Fluxo
1. O grupo lê `spec.md` e responde os pontos "a decidir".
2. Ajustar o que precisar (é só Markdown).
3. Implementar **uma tarefa de cada vez**, na ordem do `tasks.md`, rodando `python tests/test_crud.py` ao fim de cada uma.
4. Marcar `[x]` na tarefa concluída e fazer o commit.

## Se quiser usar a ferramenta Spec Kit de verdade
Ela precisa de Python 3.11+, do `uv` e de um agente de código compatível, e os comandos rodam no chat do agente, não no terminal:

```
uv tool install specify-cli
specify init . --integration <seu-agente>
/speckit-constitution   /speckit-specify   /speckit-plan   /speckit-tasks   /speckit-implement   /speckit-converge
```

O Spec Kit cria a própria estrutura. Para não duplicar, use o conteúdo destes arquivos como **entrada** dos comandos `/speckit-constitution` e `/speckit-specify` em vez de sobrescrever as pastas. O Spec Kit não fornece IA nem tokens: o custo depende do agente e do modelo escolhidos.
