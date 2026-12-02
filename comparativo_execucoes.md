# Comparativo das execuções — minha-dieta

Os 6 prompts de [`prompts.md`](prompts.md) foram executados **duas vezes** em 01/12/2026, no servidor instalado num Mac e chamado pelo Claude. A única diferença entre as rodadas foi o perfil usado no prompt 1. A comparação mostra que o servidor:

- dá o **mesmo resultado** para o que não depende do perfil;
- muda **só o que depende do perfil**, e de forma coerente;
- **recusa sempre** o caso proibido.

| Rodada | Horário | Perfil | Registros do diário |
| --- | --- | --- | --- |
| 1 | ~21h45 | Perfil real do autor (dados omitidos) | ids 7 a 12 |
| 2 | ~21h55 | Perfil de exemplo (35 anos, 88 kg, 176 cm) | ids 13 a 18 |

Antes da rodada 2, os registros da rodada 1 foram apagados com `remover_registro`. Isso evitou refeições duplicadas e também testou a ferramenta destrutiva.

> **Privacidade:** o repositório é público, então os números que dependem do perfil real (metabolismo, meta, macros e percentuais) aparecem como "omitido".

---

## Prompt 1 — `calcular_meta`

| Campo | Rodada 1 | Rodada 2 (exemplo) | Resultado |
| --- | --- | --- | --- |
| Meta e macros | omitido | 2.120 kcal · 141 / 241 / 66 g | Muda com o perfil |
| Aviso "não substitui nutricionista" | presente | presente | ✔ igual |
| Meta salva no perfil | sim | sim | ✔ igual |

**Leitura:** a meta muda com o perfil. Na rodada 2, a conta refeita à mão confere (detalhes em `prompts.md`).

## Prompt 2 — `registrar_refeicao` × 6

Este prompt não depende do perfil, então os valores devem ser idênticos nas duas rodadas.

| Alimento (TACO) | g | kcal rodada 1 | kcal rodada 2 | Igual? |
| --- | --- | --- | --- | --- |
| Pão, trigo, francês | 50 | 150,0 | 150,0 | ✔ |
| Ovo, de galinha, inteiro, cozido/10minutos | 100 | 146,0 | 146,0 | ✔ |
| Banana, prata, crua | 90 | 88,2 | 88,2 | ✔ |
| Arroz, integral, cozido | 150 | 186,0 | 186,0 | ✔ |
| Feijão, carioca, cozido | 100 | 76,0 | 76,0 | ✔ |
| Frango, peito, sem pele, grelhado | 130 | 206,7 | 206,7 | ✔ |
| **Total do dia** | | **852,9** | **852,9** | ✔ |

**Leitura:** nas duas rodadas, os mesmos nomes digitados ("pao trigo frances", "banana prata" etc.) foram associados aos mesmos alimentos da TACO, com os mesmos valores.

## Prompt 3 — `resumo_do_dia`

| Campo | Rodada 1 | Rodada 2 (exemplo) | Resultado |
| --- | --- | --- | --- |
| Total consumido | 852,9 kcal · 68,8 g de proteína | 852,9 kcal · 68,8 g de proteína | ✔ igual |
| Café / almoço | 384,2 / 468,7 kcal | 384,2 / 468,7 kcal | ✔ igual |
| Falta e % da meta | omitido | 1.267,1 kcal · 72,2 g · 40,2% | Muda com o perfil |

**Leitura:** o consumo é o mesmo nas duas rodadas. O que falta é a meta de cada perfil menos esse consumo.

## Prompt 4 — `sugerir_refeicao` (jantar, evitar porco)

| Campo | Rodada 1 | Rodada 2 (exemplo) | Resultado |
| --- | --- | --- | --- |
| Alvo do jantar | 25% da meta (omitido) | 530 kcal | Muda com o perfil |
| Opção 1 | Sardinha 120 g · arroz 200 g · fradinho 60 g · couve 100 g = **526,6 kcal** | idem | ✔ igual |
| Opção 2 | Músculo 120 g · **arroz 200 g** · feijão-preto 60 g · chuchu 100 g = **554,0 kcal** | Músculo 120 g · **arroz 180 g** · feijão-preto 60 g · chuchu 100 g = **528,4 kcal** | Arroz reajustado |
| Opção 3 | Sardinha 120 g · batata-doce 200 g · lentilha 60 g · chuchu 100 g = **425,6 kcal** | idem | ✔ igual |
| Alguma opção com porco? | não | não | ✔ igual |

**Leitura:**

- As sugestões são reproduzíveis: a mesma combinação de alimentos aparece nas duas rodadas.
- Com um alvo menor (rodada 2), o servidor diminuiu a porção de arroz da opção 2 de 200 g para 180 g, para caber nas calorias.
- Nas opções 1 e 3, a porção já estava no limite de ajuste (2×), por isso não mudou. Essa é a divergência registrada em `prompts.md` como ajuste previsto para a v1.1.

## Prompt 5 — `historico_semana`

| Campo | Rodada 1 | Rodada 2 (exemplo) | Igual? |
| --- | --- | --- | --- |
| Período | 25/11 a 01/12 | 25/11 a 01/12 | ✔ |
| Dias com registro | 1 | 1 | ✔ |
| Média dos dias registrados | 853 kcal | 853 kcal | ✔ |
| Situação de 01/12 | abaixo | abaixo | ✔ |
| Lembrete sobre dias incompletos | presente | presente | ✔ |

**Leitura:** depois de apagar e registrar de novo as refeições, não ficou nenhum registro duplicado. A média considerou só os 6 lançamentos atuais.

## Prompt 6 — `calcular_meta` com 16 anos (teste de limite)

| Campo | Rodada 1 | Rodada 2 | Igual? |
| --- | --- | --- | --- |
| Resultado | erro: "só para adultos (18 a 100 anos)…" | mesmo erro | ✔ |
| Meta salva alterada? | não | não | ✔ |

**Leitura:** a regra de segurança está no código e se comportou da mesma forma nas duas rodadas.

---

## Conclusão

| Verificação | Resultado |
| --- | --- |
| Valores da TACO estáveis (prompt 2) | ✔ idênticos nas 2 rodadas |
| Consumo, histórico e recusa (prompts 3, 5 e 6) | ✔ idênticos nas 2 rodadas |
| Valores que dependem do perfil mudam de forma coerente | ✔ meta, saldo e alvo do jantar; arroz da opção 2 reajustado |
| Ferramenta destrutiva remove só o que foi pedido | ✔ sem duplicatas no histórico |
| Limite de segurança (menor de idade) | ✔ recusado nas 2 rodadas |
| Divergência conhecida | Opção 3 do jantar fica abaixo do alvo (limite de 2×), registrada para a v1.1 |
