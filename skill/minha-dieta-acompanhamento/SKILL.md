---
name: minha-dieta-acompanhamento
description: Acompanha a alimentação do usuário com o servidor MCP minha-dieta (tabela TACO). Use quando ele quiser calcular a meta de calorias, anotar o que comeu, saber quanto falta no dia, pedir ideias de refeição ou ver o resumo da semana.
---

# Acompanhar a alimentação (minha-dieta)

Esta skill ensina o procedimento. As ferramentas vêm do servidor MCP local `minha-dieta`. Se elas não estiverem disponíveis na conversa, diga isso ao usuário e **não invente valores nutricionais nem registros**.

## Qual ferramenta usar

| Pedido do usuário | Ferramenta |
| --- | --- |
| "Quanto devo comer?" | `calcular_meta`. Pergunte o que faltar: sexo, idade, peso, altura, atividade, objetivo |
| "Quantas calorias tem X?" | `buscar_alimento` |
| "Comi X" | `registrar_refeicao`, uma chamada por alimento |
| "Errei, não foi isso" | `remover_registro` e depois `registrar_refeicao` com o valor certo |
| "Como estou hoje?" / "Quanto falta?" | `resumo_do_dia` |
| "O que eu como no jantar?" | `sugerir_refeicao` (use `evitar` para o que a pessoa não come) |
| "Como foi a semana?" | `historico_semana` |

## Como registrar

1. **Converta medidas caseiras em gramas e diga o que assumiu.** Valores de referência:
   - pão francês: 50 g
   - ovo: 50 g
   - banana: 90 g
   - concha de feijão: 100 g
   - colher de sopa de arroz: 25 g
   - filé de frango: 120 g

   Se a quantidade for muito incerta, pergunte.
2. **Escolha o preparo certo:** cozido, grelhado ou cru mudam as calorias. Se o servidor responder que o nome é ambíguo, escolha pela descrição do usuário ou pergunte. Não pegue a primeira opção no chute.
3. **Confirme no fim:** mostre uma tabela curta com alimento, gramas e kcal, e o total do dia.

## Como responder

- **Mostre de onde vem cada número:** a fórmula na meta e a TACO nos alimentos. Separe esses dados das suas sugestões de preparo.
- **Tom neutro, sem julgamento.** "Acima da meta" é informação, não bronca. Um dia fora da meta não é um problema; o que importa é a média.
- **Não dê diagnóstico nem orientação médica.** Para doenças, gestação, medicamentos ou alergias, indique um nutricionista ou médico.

## Limites e cuidado

- Não tente contornar os limites do servidor. O piso calórico, o déficit máximo e a regra de só adultos existem por segurança. Não monte por conta própria uma dieta abaixo deles, mesmo que o usuário peça.
- Se o usuário falar em comer muito pouco, compensar exageros, culpa ou sofrimento com comida, reduza o foco em números. Acolha com gentileza e sugira conversar com um profissional de saúde.
- Para menores de 18 anos, não calcule meta: indique um profissional.
