# Gerador de Coleção de Testes Postman

[Read in English](README.md)

Este projeto é uma ferramenta de linha de comando (CLI) desenvolvida em Python que automatiza a criação de coleções de testes de robustez no Postman. A partir de um comando cURL, a ferramenta gera uma estrutura completa de testes, cobrindo cenários de sucesso, falhas em headers, body e parâmetros de URL.

## ✨ Features

* **Parsing de cURL**: Interpreta comandos cURL complexos, incluindo os de múltiplas linhas.
* **Geração Automática de Testes**: Cria automaticamente uma suíte de testes de robustez.
* **Estrutura Organizada**: Organiza os testes em pastas distintas para facilitar a navegação: `Operation Flow`, `Headers Tests`, `Body Tests` e `Params Tests`.
* **Ampla Cobertura de Testes**: Gera testes para diversos cenários, como campos vazios, nulos, ausentes, tipos de dados inválidos (strings, números e **booleanos**), e valores com tamanho excedido.
* **Processamento em Lote**: Permite inserir múltiplos comandos cURL em uma única execução.
* **Saída Personalizada**: Salva as coleções geradas em um diretório especificado pelo usuário.
* **Validação de Input**: Verifica se o comando inserido é um cURL válido e ignora headers malformados para prevenir crashes.

## 🚀 Como Funciona

A ferramenta gera uma coleção Postman com a seguinte estrutura:

### 📁 Body Tests
Se a requisição original possuir um corpo (body) em formato JSON, esta pasta conterá testes para cada campo.
* **Testes por Campo**: Para cada chave do JSON, são gerados testes com valor **vazio**, **nulo** e com o **campo ausente**.
* **Testes de Tipo**: Valida o comportamento ao enviar um tipo de dado incorreto (ex: um número para um campo string).
* **Testes de Tamanho**: Envia strings com mais de 255 caracteres e números muito grandes.
* **Testes para Booleanos**: Se um campo for `true` ou `false`, gera testes com o **valor oposto** (ex: `true` -> `false`) e com um **tipo inválido** (ex: "not_a_boolean").
* **Estruturas Aninhadas**: A lógica é aplicada recursivamente para objetos e arrays dentro do body.

*(As outras seções como Operation Flow, Headers Tests, etc., permanecem as mesmas)*

## ▶️ Como Usar

1.  Clone este repositório para a sua máquina local.
2.  Abra um terminal na pasta raiz do projeto.
3.  Execute o script principal:
    ```sh
    python main.py
    ```
4.  O programa solicitará o **nome da pasta** para salvar as coleções.
5.  **Cole o comando cURL** que deseja testar. Para finalizar a entrada de múltiplas linhas, pressione `Ctrl+D` (Linux/macOS) ou `Ctrl+Z`+`Enter` (Windows).
6.  Digite um **nome para a coleção Postman**.
7.  O programa pedirá um novo cURL. Você pode repetir o processo ou digitar `exit` para encerrar.