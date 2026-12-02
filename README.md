# minha-dieta — servidor MCP local para acompanhar uma alimentação saudável

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![MCP](https://img.shields.io/badge/MCP-SDK%202.x-orange) ![testes](https://img.shields.io/badge/testes-26%20ok-brightgreen) ![licença](https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey)

Projeto final **"Meu conector, minha vida"** do módulo Ambiente Claude · Autor: **Lenno Cardoso**

📄 [Apresentação da ideia (PDF, 7 páginas)](apresentacao.pdf) · 💬 [Prompts com perguntas e respostas reais](prompts.md) · 📊 [Comparativo de 2 execuções](comparativo_execucoes.md) · 🖼️ [Evidências das chamadas](evidencias/)


Comecei a cuidar da alimentação e esbarrei em três problemas:

- não sei quantas calorias e quanto de proteína devo comer por dia;
- anotar o que comi em app de academia é chato, cheio de anúncio, e os alimentos nem sempre são os do prato brasileiro;
- na hora de montar o prato, não sei o que cabe no que ainda falta para o dia.

O **minha-dieta** dá ao Claude a **tabela TACO** (Unicamp), com cerca de 590 alimentos brasileiros, e ferramentas para:

- calcular uma meta diária com **limites seguros**;
- guardar o diário de refeições **no meu computador**;
- sugerir pratos que cabem no saldo do dia.

## Arquivos

| Arquivo | Para que serve |
| --- | --- |
| `minha_dieta_server.py` | Servidor MCP em Python, com transporte stdio |
| `requirements.txt` | Dependências: só `mcp` 2.x; o resto vem com o Python |
| `dados/taco.csv` | Tabela TACO, apenas leitura (fonte em `dados/LEIA-ME-TACO.txt`) |
| `prompts.md` | 6 prompts com pergunta, ferramenta chamada, retorno e resposta (execução real em 01/12/2026) |
| `evidencias/` | Prints das chamadas de ferramenta |
| `comparativo_execucoes.md` | Comparação de 2 rodadas de execução (perfil real omitido × perfil de exemplo) |
| `testes/teste_funcoes.py` | 26 testes: cálculo da meta, limites de segurança, busca e sugestões |
| `testes/cliente.py` | Cliente MCP que simula um dia de uso |
| `apresentacao.html` / `apresentacao.pdf` | Panfleto da ideia, em 7 páginas |
| `skill/minha-dieta-acompanhamento.zip` | Skill opcional que ensina o Claude a usar o servidor (fonte em `skill/minha-dieta-acompanhamento/`) |
| `LICENSE` | Licença MIT do código (a TACO tem regras próprias de citação) |

## Evidências

| Prompt 1: `calcular_meta` | Prompt 6: limite de idade |
| --- | --- |
| ![calcular_meta](evidencias/prompt1_calcular_meta.jpg) | ![limite de idade](evidencias/prompt6_limite_idade.jpg) |

Os prints dos 6 prompts estão em [`evidencias/`](evidencias/), e as perguntas, chamadas e respostas completas estão em [`prompts.md`](prompts.md).

## Ferramentas

| Ferramenta | O que faz | Escreve? |
| --- | --- | --- |
| `calcular_meta(sexo, idade, peso_kg, altura_cm, atividade, objetivo)` | Meta diária de kcal, proteína, carboidrato e gordura (Mifflin-St Jeor) | Salva o perfil |
| `buscar_alimento(termo, limite?)` | Nutrientes por 100 g na TACO | Não |
| `registrar_refeicao(alimento, gramas, refeicao, data?)` | Anota no diário o que foi comido | Diário |
| `remover_registro(registro_id)` | Apaga **um** lançamento errado | Diário (destrutiva) |
| `resumo_do_dia(data?)` | Total do dia por refeição, comparado à meta, e quanto falta | Não |
| `sugerir_refeicao(refeicao, kcal_alvo?, evitar?, variacao?)` | 3 opções de prato com porções em gramas | Não |
| `historico_semana(ate?)` | Calorias e proteína dos últimos 7 dias, e média | Não |

Refeições aceitas: `cafe_da_manha`, `lanche_manha`, `almoco`, `lanche_tarde`, `jantar` e `ceia`. Apelidos como "café", "janta" e "lanche" também funcionam.

## Como a meta é calculada

1. **Metabolismo basal (TMB)**, pela fórmula de Mifflin-St Jeor: `10 × peso + 6,25 × altura − 5 × idade`, somando 5 para homens ou subtraindo 161 para mulheres.
2. **Gasto total** = TMB × fator de atividade. Os fatores vão de 1,2 (sedentário) a 1,9 (muito intenso).
3. **Objetivo:**
   - *manter*: meta = gasto total;
   - *perder*: déficit de 15%, limitado a 500 kcal;
   - *ganhar*: superávit de 10%, limitado a 300 kcal.
4. **Macros:**
   - proteína de 1,6 g/kg para perder ou ganhar e 1,2 g/kg para manter, até 35% das calorias;
   - gordura em 28% das calorias;
   - carboidrato com o restante.

## Limites de segurança (estão no código, não só no prompt)

- **Só para adultos.** Idades fora de 18 a 100 anos são recusadas, com a orientação de procurar um profissional.
- **Déficit moderado.** A redução é de no máximo 15% ou 500 kcal. Pedidos como "secar 10 kg" não são um objetivo aceito.
- **Piso mínimo.** A meta para perder peso nunca fica abaixo de 1.500 kcal (homens), 1.200 kcal (mulheres) ou do próprio metabolismo basal.
- **Sem déficit abaixo do peso.** Com IMC menor que 18,5, o servidor não calcula déficit: mantém a meta de manutenção e recomenda procurar um profissional.
- **Alerta de média baixa.** Se a média da semana ficar abaixo do piso, `historico_semana` sugere conversar com um nutricionista ou médico.
- **Sem diagnóstico.** O servidor não dá orientação médica, e as respostas lembram que a meta é uma estimativa.
- **Sem dados inventados.** Alimentos sem valor na TACO ficam de fora; nada é preenchido por estimativa.

## Instalação no Mac (Claude Desktop)

Requer **Python 3.10 ou superior**. Confira com `python3 --version`; se for 3.9, instale com `brew install python@3.12`.

```bash
git clone https://github.com/lennojscardoso/minha-dieta.git ~/minha-dieta
cd ~/minha-dieta
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python testes/teste_funcoes.py                              # 26 testes
python testes/cliente.py minha_dieta_server.py --limpar      # simula um dia e apaga o banco de teste
```

### Registrar no Claude Desktop

Abra **Claude Desktop → Settings → Developer → Edit Config**. O arquivo é `~/Library/Application Support/Claude/claude_desktop_config.json`. Acrescente `minha-dieta` dentro de `mcpServers`, mantendo os servidores que já existem:

```json
{
  "mcpServers": {
    "minha-dieta": {
      "command": "/Users/SEU_USUARIO/minha-dieta/.venv/bin/python",
      "args": ["/Users/SEU_USUARIO/minha-dieta/minha_dieta_server.py"]
    }
  }
}
```

Use caminhos absolutos; rode `pwd` dentro da pasta para ver o seu. Depois, feche o Claude Desktop por completo (⌘Q) e abra de novo.

**Se o servidor não aparecer**, veja o log em `~/Library/Logs/Claude/mcp-server-minha-dieta.log`.

## Regras técnicas e de segurança do servidor

1. **Local, stdio e sem internet.** Nenhuma ferramenta acessa a rede, e não há porta aberta.
2. **Sem caminho, SQL ou comando livre.** A TACO é lida de um arquivo fixo, só para leitura. O diário fica num banco fixo (`dados/minha_dieta.db`), com consultas parametrizadas.
3. **Entrada validada.**
   - Gramas de 1 a 2.000.
   - Datas no formato AAAA-MM-DD, sem datas futuras e com no máximo 1 ano para trás.
   - Refeição precisa estar na lista.
   - "Evitar" aceita até 10 palavras de até 30 caracteres.
   - Alimento ambíguo não é escolhido no chute: o servidor devolve as opções com o id de cada uma.
4. **Escrita declarada.**
   - 4 ferramentas são só de leitura (`readOnlyHint=true`).
   - Só `remover_registro` é destrutiva (`destructiveHint=true`) e apaga um único lançamento por vez. Não existe "apagar tudo".
   - O Claude Desktop pede aprovação antes de usar uma ferramenta.
5. **Privacidade.** Peso, altura, idade e o que eu como ficam só no meu computador.
6. **Protocolo limpo.** Nada é impresso em stdout; os logs vão para stderr.

> Lembrete da aula 4: "não sugira dietas extremas" no prompt orienta o modelo, mas não impede. O que impede é o servidor **não calcular** metas fora dos limites.

## Fonte dos dados

TACO, Tabela Brasileira de Composição de Alimentos, 4ª ed. revisada e ampliada, NEPA/UNICAMP, 2011. A reprodução é permitida desde que a fonte seja citada. A versão em CSV vem do projeto [taco-api](https://github.com/raulfdm/taco-api) (licença MIT).
