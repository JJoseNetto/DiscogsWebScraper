# Discogs Web Scraper - Teste de Engenharia de Dados

Este projeto é uma solução para o teste técnico de Engenharia de Dados, coletando dados de artistas musicais do site Discogs (https://www.discogs.com/pt_BR) via API oficial. O scraper seleciona um gênero musical, coleta dados de 10 artistas únicos associados a releases nesse gênero, e para cada artista, extrai até 10 álbuns distintos com faixas detalhadas. Os dados são modelados em dataclasses para clareza, deduplicados (ex: estilos/membros únicos) e exportados em formato JSONL simples.

## Funcionalidades
- **Coleta de dados**: Gênero, nome do artista, membros, sites, álbuns (ano, nome, gravadora, estilos, faixas com número/duração/ID único).
- **IDs únicos**: Gerados via MD5 hash (determinísticos e curtos, 16 chars) para artistas (baseado em nome + gênero) e faixas (baseado em álbum + posição + nome).
- **Deduplicação**: Estilos, membros e sites são únicos por entidade.
- **Rate limiting**: Respeita o limite da API (60 req/min) com delay de 1.5s e retry em 429.
- **Saída**: JSONL com uma linha por artista (agrupamento hierárquico: Artist > Albums > Tracks).

Exemplo de linha JSONL (simplificado):
```json
{
  "artist_id": "a1b2c3d4e5f67890",
  "artist_name": "Miles Davis",
  "genre": "jazz",
  "members": ["Miles Davis"],
  "sites": ["https://milesdavis.com"],
  "albums": [
    {
      "album_id": "f1e2d3c4b5a69780",
      "album_name": "Kind of Blue",
      "release_year": "1959",
      "label": "Columbia",
      "styles": ["Cool Jazz", "Modal Jazz"],
      "tracks": [
        {"track_number": "A1", "track_name": "So What", "duration": "9:22", "track_id": "t1x2y3z4a5b6c7d8"}
      ]
    }
  ]
}
```

## Requisitos
- **Python**: 3.8+ (testado em 3.12).
- **Dependências**: Apenas `requests` (instalado via `pip install requests`).
- **Token Discogs**: Crie uma conta gratuita em https://www.discogs.com, gere um token de usuário em https://www.discogs.com/developers (seção "Personal Access Tokens"). É obrigatório para autenticação e rate limit.

## Instalação e Setup
1. Clone o repositório:
   ```
   git clone <seu-repo-url>
   cd teste-tecnico-discogs
   ```
2. Instale dependências:
   ```
   pip install requests
   ```
3. (Opcional) Configure ambiente virtual:
   ```
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # ou venv\Scripts\activate  # Windows
   pip install requests
   ```

## Execução
Rode o scraper com token e gênero (ex: "rock", "electronic", "jazz" – case-insensitive):
```
python discogs_scraper.py <SEU_TOKEN> <GENERO>
```
- **Exemplos**:
  ```
  python discogs_scraper.py mGzVbQkfmFUBWVvjfsjDQrxLUwEKiwNwEuuovEyQ rock
  python discogs_scraper.py mGzVbQkfmFUBWVvjfsjDQrxLUwEKiwNwEuuovEyQ electronic
  ```
- **Saída**: Arquivo `discogs_data.jsonl` no diretório atual, com ~10 artistas (cada um com ~5-10 álbuns reais, dependendo do artista). Tempo estimado: 2-5 minutos (devido a rate limit).
- **Logs**: Exibe progresso (autenticação, artistas encontrados, álbuns coletados). Erros (ex: rate limit) são logados e retryados.

Se o token não for fornecido via CLI, o script pede interativamente.

## Testes Unitários
Os testes cobrem dataclasses, geração de IDs, deduplicação, serialização JSON, exportação e casos extremos (mockados para evitar chamadas reais à API).

- Rode os testes:
  ```
  python test_discogs_scraper.py
  ```
- **Cobertura**: 100% das funções não-API (dataclasses, utils). Use `coverage` para relatórios detalhados se desejar (`pip install coverage; coverage run test_discogs_scraper.py; coverage report`).

## Limitações e Melhorias
- **Rate Limit**: Respeitado, mas coleta pode ser lenta; para produção, use async ou filas.
- **Gêneros**: Funciona com termos comuns do Discogs (ex: "rock" retorna The Beatles, Nirvana). Para subgêneros, teste "punk rock".
- **Fallback Jazz**: Se busca falhar, usa lista hardcoded de artistas famosos (apenas para jazz).
- **Melhorias sugeridas**: Integração com Airflow para ETL, validação de schema com Pydantic, ou cache Redis para IDs.

## Estrutura do Projeto
```
.
├── discogs_scraper.py     # Script principal
├── test_discogs_scraper.py # Testes unitários
├── README.md              # Este arquivo
└── discogs_data.jsonl     # Saída gerada (exemplo)
```

---
