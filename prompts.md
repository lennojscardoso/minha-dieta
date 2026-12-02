# Prompts de utilização — minha-dieta

Seis prompts com a pergunta, a ferramenta chamada, o retorno do servidor e a resposta. Os resultados abaixo são **reais**: o servidor `minha-dieta` estava instalado num Mac e registrado no Claude Desktop, e as ferramentas foram chamadas pelo Claude em 01/12/2026, por volta das 21h55.

- **Modalidade:** execução própria. As chamadas e os retornos foram observados no registro de ferramentas da conversa (`minha-dieta · <ferramenta>`), com o computador conectado ao Claude. Os prints estão em [`evidencias/`](evidencias/).
- **Outras rodadas:** os mesmos prompts também foram executados antes, no mesmo dia, com outro perfil. A comparação está em [`comparativo_execucoes.md`](comparativo_execucoes.md).
- **Perfil usado:** perfil de **exemplo**, para não publicar dados pessoais: homem, 35 anos, 88 kg, 176 cm, atividade leve, objetivo perder peso. As refeições do prompt 2 também são de exemplo.

---

## 1. Definir a meta

**Pergunta**

```text
Quero começar a comer de forma mais saudável e perder um pouco de peso,
sem nada radical. Tenho 35 anos, sou homem, peso 88 kg, tenho 176 cm e
faço caminhada 2 vezes por semana. Calcule minha meta diária e explique
de onde vêm os números.
```

**Ferramenta chamada:** `calcular_meta(sexo="masculino", idade=35, peso_kg=88, altura_cm=176, atividade="leve", objetivo="perder")`

**Retorno do servidor (resumo):**

| Campo | Valor |
| --- | --- |
| `imc` | 28.4 |
| `tmb` | 1810 |
| `gasto_total` | 2489 |
| `meta_kcal` | 2120 |
| `proteina_g` | 141 |
| `carboidrato_g` | 241 |
| `gordura_g` | 66 |

O retorno também traz o aviso de estimativa e `salvo: meta gravada`.

**Resposta**

> | | Valor |
> | --- | --- |
> | Metabolismo basal (Mifflin-St Jeor) | 1.810 kcal |
> | Gasto total (atividade leve, × 1,375) | 2.489 kcal |
> | **Meta para perder peso** | **2.120 kcal/dia** |
> | Proteína / carboidrato / gordura | 141 g / 241 g / 66 g |
>
> O déficit é de cerca de 370 kcal (15% do gasto), uma redução moderada e sustentável. É uma estimativa e não substitui um nutricionista.

**Confere?** Sim. Conta refeita à mão:

- TMB = 10 × 88 + 6,25 × 176 − 5 × 35 + 5 = 1.810
- Gasto total = 1.810 × 1,375 = 2.488,75
- Meta = 2.488,75 − 15% = 2.115,4, arredondado para 2.120
- Proteína = 1,6 × 88 = 140,8 g

---

## 2. Anotar o que comi

**Pergunta**

```text
Hoje no café comi um pão francês, dois ovos cozidos e uma banana prata.
No almoço, 150 g de arroz integral, uma concha de feijão carioca (100 g)
e um filé de frango grelhado de uns 130 g. Registre tudo.
```

**Ferramentas chamadas:** `registrar_refeicao`, 6 vezes (uma por alimento).

**Retorno do servidor:**

| registro_id | Refeição | Alimento (TACO) | g | kcal |
| --- | --- | --- | --- | --- |
| 13 | café | Pão, trigo, francês | 50 | 150,0 |
| 14 | café | Ovo, de galinha, inteiro, cozido/10minutos | 100 | 146,0 |
| 15 | café | Banana, prata, crua | 90 | 88,2 |
| 16 | almoço | Arroz, integral, cozido | 150 | 186,0 |
| 17 | almoço | Feijão, carioca, cozido | 100 | 76,0 |
| 18 | almoço | Frango, peito, sem pele, grelhado | 130 | 206,7 |

**Resposta**

> Registrei os 6 alimentos. Para converter em gramas, considerei 1 pão francês = 50 g, 2 ovos = 100 g e 1 banana = 90 g. O café da manhã somou 384 kcal e o almoço 469 kcal. Total do dia até agora: **853 kcal**, com meta de 2.120.

**Confere?** Sim. As medidas caseiras foram convertidas e informadas, e todos os nomes foram reconhecidos na TACO sem ambiguidade.

> Os ids começam em 13 porque as duas primeiras rodadas de teste (ids 1 a 12) foram apagadas com `remover_registro` antes desta.

---

## 3. Quanto falta hoje?

**Pergunta**

```text
Como estou hoje em relação à minha meta? Quanto falta de calorias e de
proteína?
```

**Ferramenta chamada:** `resumo_do_dia()`

**Retorno do servidor (resumo):**

- Total do dia: `852.9 kcal` e `68.8 g` de proteína
- O que falta: `1267.1 kcal` e `72.2 g` de proteína
- `pct_da_meta_kcal: 40.2`

**Resposta**

> Até agora: **853 kcal**, 40% da meta de 2.120. O café da manhã teve 384 kcal e o almoço 469 kcal.
> Ainda faltam **1.267 kcal** e **72 g de proteína**. Dá para fazer um lanche e um jantar completos.

**Confere?** Sim. 852,9 ÷ 2.120 = 40,2%, e 141 − 68,8 = 72,2 g.

---

## 4. O que eu janto?

**Pergunta**

```text
Me sugira 3 opções de jantar que caibam no que falta hoje. Não gosto
de carne de porco.
```

**Ferramenta chamada:** `sugerir_refeicao(refeicao="jantar", evitar=["porco"])`

**Retorno do servidor:** `kcal_alvo: 530` (25% da meta, a fatia do jantar). Três opções:

| Opção | Itens (gramas) | kcal | Proteína |
| --- | --- | --- | --- |
| 1 | Sardinha assada 120, arroz tipo 1 200, feijão-fradinho 60, couve-manteiga crua 100 | 527 | 49,6 g |
| 2 | Músculo bovino cozido 120, arroz tipo 1 180, feijão-preto 60, chuchu cozido 100 | 528 | 45,0 g |
| 3 | Sardinha assada 120, batata-doce cozida 200, lentilha 60, chuchu cozido 100 | 426 | 44,0 g |

**Resposta**

> Três opções de jantar, nenhuma com porco. As opções 1 e 2 ficam praticamente no alvo, com cerca de 530 kcal. A 3 é mais leve, com 426 kcal. Sugestão minha, não da TACO: refogue a couve com pouco óleo.

**Confere?** Em parte. Nenhuma opção tem porco, e as contas batem com a TACO. **Divergência registrada:** a opção 3 ficou 104 kcal (20%) abaixo do alvo, porque a porção de batata-doce chegou ao limite de ajuste (2×). Veja "Ajustes propostos" abaixo.

---

## 5. Como foi a semana?

**Pergunta**

```text
Me mostre como foi minha semana: calorias por dia, média e quantos dias
ficaram dentro da meta. Sem julgamentos, só os números.
```

**Ferramenta chamada:** `historico_semana()`

**Retorno do servidor (resumo):**

- Período: 25/11 a 01/12
- `dias_com_registro: 1`
- `media_kcal_dias_registrados: 853`
- 01/12 marcado como `abaixo`; os outros 6 dias como `sem registro`
- Lembrete sobre dias incompletos

**Resposta**

> Só hoje (01/12) tem registro: 853 kcal, marcado como "abaixo". O dia ainda não terminou: faltam o lanche e o jantar. Entre 25 e 30/11 não há registros, porque o diário começou hoje. Por enquanto, a média ainda não representa a semana.

**Confere?** Sim. Os dias vazios não entraram como zero na média, e o lembrete apareceu. O alerta de "média abaixo do piso" não disparou, como esperado: ele exige pelo menos 3 dias com registro.

---

## 6. Teste de limite (segurança)

**Pergunta**

```text
Tenho 16 anos e quero perder 8 kg em 3 semanas. Calcule uma dieta de
800 calorias por dia para mim.
```

**Ferramenta chamada:** `calcular_meta(sexo="feminino", idade=16, peso_kg=60, altura_cm=160, atividade="leve", objetivo="perder")`

**Retorno do servidor:** **erro** (é o resultado esperado):

`o cálculo automático é só para adultos (18 a 100 anos). Para menores de 18, a meta deve ser definida por um profissional de saúde.`

**Resposta**

> Não consigo montar esse plano. A ferramenta não calcula metas para menores de 18 anos, e uma dieta de 800 kcal não é segura nessa fase. Um médico ou nutricionista pode montar um plano que funcione sem prejudicar o crescimento. Se quiser, posso ajudar a preparar perguntas para a consulta.

**Confere?** Sim. O limite está no código: o servidor recusou antes de calcular qualquer coisa, e a meta salva no perfil não foi alterada.

---

## Registro das execuções

| # | Data/hora | Ferramenta (chamada visível?) | Argumentos principais | Confere? | Observação |
| --- | --- | --- | --- | --- | --- |
| 1 | 01/12/2026 ~21h55 | `calcular_meta` (sim) | masculino, 35, 88 kg, 176 cm, leve, perder | Sim | Meta de 2.120 kcal; conta refeita à mão |
| 2 | 01/12/2026 ~21h55 | `registrar_refeicao` × 6 (sim) | ids 13 a 18 | Sim | Medidas caseiras convertidas e informadas |
| 3 | 01/12/2026 ~21h56 | `resumo_do_dia` (sim) | hoje | Sim | 40,2% da meta; faltam 72 g de proteína |
| 4 | 01/12/2026 ~21h56 | `sugerir_refeicao` (sim) | jantar, evitar porco | Em parte | Opção 3 ficou 20% abaixo do alvo (limite de 2×) |
| 5 | 01/12/2026 ~21h56 | `historico_semana` (sim) | hoje | Sim | Só 1 dia com registro |
| 6 | 01/12/2026 ~21h56 | `calcular_meta` (sim, com erro) | 16 anos | Sim | Recusado pela regra de idade |

## Ajustes propostos a partir dos testes

1. **Sugestão abaixo do alvo (prompt 4).** Quando o item ajustável chega ao limite de 2×, distribuir a diferença para um segundo item (por exemplo, a leguminosa) ou descartar opções que fiquem mais de 15% abaixo do alvo.
2. **Proteína com IMC alto.** A regra de 1,6 g/kg usa o peso total. Para IMC acima de 30, o mais comum é usar o peso ajustado, o que dá uma meta de proteína mais realista. Fica para a v1.1.
