---
name: busca-passagens
description: |
  Busca e monitora precos de passagens aereas via Google Flights. Use quando o usuario quiser:
  - Consultar preco de passagem entre duas cidades em datas especificas
  - Comparar preco por companhia aerea (LATAM, Gol, Azul...)
  - Ver horarios, aeroportos e precos de voos diretos por trecho
  - Gerar link de compra pre-preenchido do Google Flights
  - Montar um monitoramento recorrente que avisa quando o preco cair
---

# Busca de Passagens Aereas

Workflow para cotar e monitorar passagens usando o Google Flights (sem API oficial,
via a lib `fast-flights`). O CLI `fly.py` vive na mesma pasta desta skill.

## Setup (primeira vez)

O CLI precisa de um venv Python com `fast-flights`. Crie ao lado da skill:

```bash
SKILL_DIR=<pasta desta skill>          # o runtime informa o base directory
python3 -m venv "$SKILL_DIR/.venv"
"$SKILL_DIR/.venv/bin/pip" install -r "$SKILL_DIR/requirements.txt"
PY="$SKILL_DIR/.venv/bin/python"; FLY="$SKILL_DIR/fly.py"
```

Aeroportos por codigo IATA. Codigo de **cidade** agrupa aeroportos: `SAO` = GRU+CGH+VCP,
`RIO` = GIG+SDU. Codigo de **aeroporto** e especifico: `CNF` = Confins/BH, `CGH` = Congonhas.
Datas em ISO `YYYY-MM-DD`. Moeda BRL, classe economica.

## Comandos

**1. Preco por companhia** (menor de cada cia):
```bash
$PY $FLY prices --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --adults 2 --children 1
```

**2. Itinerarios de um trecho** (horario, aeroporto, cia, preco; so diretos por padrao):
```bash
$PY $FLY itin --from SAO --to CNF --out 2026-10-30 --adults 1          # so a ida
$PY $FLY itin --from CNF --to SAO --out 2026-11-03 --adults 1          # so a volta
# --all-stops inclui voos com conexao
```

**3. Link de compra** (Google Flights pre-preenchido):
```bash
$PY $FLY link --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --adults 2 --children 1
$PY $FLY link ... --airline LA   # filtra 1 cia no link (LA=LATAM, G3=Gol, AD=Azul)
```
`--airline` so vale no `link` (filtra o Google Flights por cia); nos outros subcomandos o
parser da lib quebra com filtro de cia, entao rode `prices`/`itin` sem ele e leia a cia na saida.

**4. Relatorio** (`prices` + `link` juntos): troque o subcomando por `report`.

Todos aceitam `--json` para saida estruturada.

## Como interpretar (importante, nao errar)

- **Round-trip mostra so a ida** na primeira tela, com o preco TOTAL da viagem. Para ver
  horarios da volta, rode `itin` no trecho inverso (one-way).
- **Preco escala com passageiros.** Rode com `--adults 1` para o preco por adulto (limpo e
  linear) e multiplique. Crianca de 2-11 (`--children`) costuma pagar quase tarifa cheia.
- **Busca de grupo (varios pax + crianca) as vezes so devolve a cia com mais disponibilidade**
  e infla o total. Sempre confira o preco por adulto (`--adults 1 prices`) para achar a cia
  mais barata real, e cheque a disponibilidade dos assentos no checkout.
- Precos one-way somados ~= round-trip da mesma cia (costuma bater).

## Montar um monitor recorrente

O subcomando `monitor` puxa o menor preco, compara com um baseline JSON e imprime a 1a linha
como `QUEDA|...`, `ALVO|...`, `SEM_QUEDA|...` ou `ERRO|...`:

```bash
$PY $FLY monitor --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 \
  --adults 1 --state <pasta>/rota.json --alert-below 550
```

Agende com o scheduler do seu runtime (ex.: cron do Ravi), respondendo no chat certo so
quando cair: se a saida comecar com `QUEDA` ou `ALVO`, avise com o novo preco e a cia;
se `SEM_QUEDA` ou `ERRO`, fique em silencio (nao spamma o usuario).

## Guardrails

- Preco muda a toda hora; o valor e referencia, o real fecha no checkout da cia.
- Feriados/alta temporada sobem muito o preco (avise se as datas cairem em feriado).
- E scraping nao-oficial do Google Flights: pode falhar/mudar de formato; se der `ERRO`,
  o monitor fica em silencio.
- Nao prometa "link direto da passagem": cada cia so gera o checkout no proprio site apos a escolha.
