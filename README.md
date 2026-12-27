# Diagnóstico de XML fiscal — laboratório

> Demonstração educacional preparada com assistência de IA para estudo e portfólio. É um laboratório novo, independente dos sistemas comerciais; não constitui evidência de experiência profissional, homologação ou domínio individual de Python.

No suporte a ERP, nem toda ocorrência exige alteração no sistema. Às vezes, é preciso isolar o problema no arquivo, conferir os registros e apresentar evidências de forma reproduzível. Este laboratório simula esse fluxo com um formato XML propositalmente **fictício**.

## O que a ferramenta verifica

| Verificação | Evidência |
| --- | --- |
| Leitura e estrutura | XML malformado, modelo desconhecido, limite de tamanho |
| Campos básicos | Identificador, modelo e operação ausentes ou inválidos |
| Itens | Código repetido no mesmo documento (regra deste laboratório) |
| Consistência | Soma dos itens diferente do total informado, usando Decimal |
| Lote | Identificador de documento duplicado entre arquivos |

```mermaid
flowchart LR
  A[XMLs fictícios] --> B[Leitura limitada]
  B --> C[Análise estrutural]
  C --> D[Consistência do documento]
  D --> E[Duplicidades no lote]
  E --> F[Relatório de ocorrências]
```

## Execute localmente

Requer Python 3.10+; sem dependências externas, credenciais, banco de dados ou acesso à rede. Os arquivos de entrada não são modificados.

```bash
python diagnostico.py exemplos/01_ok.xml exemplos/02_inconsistente.xml
```

Saída esperada:

```text
exemplos/01_ok.xml: 0 ocorrência(s)
exemplos/02_inconsistente.xml: 3 ocorrência(s)
  CAMPO_AUSENTE: Documento/Operacao
  ITEM_REPETIDO: Código A-01 aparece 2 vezes (regra didática).
  TOTAL_DIVERGENTE: Informado: 21.00; calculado: 20.00.
```

Para integração com outra ferramenta ou análise de duplicidade entre arquivos:

```bash
python diagnostico.py --json exemplos/01_ok.xml exemplos/03_duplicado.xml
```

O código de saída é **0** quando não há ocorrências, **1** quando há ocorrências de diagnóstico e **2** para erro de uso da CLI.

## Testes

```bash
python -m unittest discover -s tests -v
```

Os testes cobrem casos positivos, divergência de totais, duplicidade de documento, XML inválido, namespace incorreto, DTD, valores não finitos, limite de tamanho, arquivo ausente, imutabilidade de entrada e retorno da CLI.

## Limites e segurança

- Não aceita XMLs fiscais reais: o namespace é `urn:demo:erp-fiscal:v1` e os IDs começam em `DEMO-`. Todos os exemplos foram inventados.
- Não valida XSD de NF-e/NFC-e, assinatura digital, chave de acesso, protocolo, tributação ou regras da SEFAZ; não emite documentos fiscais.
- A igualdade entre a soma e o total e a repetição de códigos são regras simplificadas, não regras fiscais.
- Limita entradas a 1 MB em UTF-8 e rejeita declarações DTD/entidades. Não é um parser de produção; não processe arquivos externos não confiáveis.
- Não contém dados de clientes, código original da Alldev, conexão ao ERP ou informações comerciais.

## Estrutura

```text
diagnostico.py        CLI e verificações
exemplos/            XMLs sintéticos
tests/               Testes unitários e da CLI
```
