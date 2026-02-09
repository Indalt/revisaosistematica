# Sistema de Apoio a Revisões Sistemáticas (PRISMA 2020 + PRISMA-S)

## Descrição

Este é um sistema local (ferramenta pessoal) desenvolvido para apoiar revisões sistemáticas e mapeamentos (scoping) com foco em:
1) Descoberta e verificação de artigos/registros em repositórios (especialmente brasileiros)
2) Verificação de status de acesso (aberto vs fechado/pago, com evidência rastreável)
3) Registro PRISMA-S das buscas
4) Triagem e extração (primeiro por metadados/resumo; leitura de texto completo fica em motor separado)

## Arquitetura

O sistema é monolítico e local, desenvolvido em Python. Prioriza metadados e status de acesso aberto com evidência, usando APIs/protocolos (OAI-PMH quando existir; endpoints abertos; agregadores).

LLMs são usadas como assistência (propor/normalizar/sugerir/explicar) mas SEM substituir regras determinísticas e sem criar "evidência" própria. Toda ação de LLM deve ser registrada (prompt, modelo, parâmetros, output, timestamp, vínculo com o objeto do sistema).

## Objetivos Operacionais

- Descobrir repositórios e bibliotecas digitais acadêmicas (teses/dissertações, TCC, artigos, dados) associados a IES brasileiras (públicas e privadas)
- Confirmar se um artigo/registo está no repositório X e se há acesso aberto ao texto completo (quando possível), registrando evidências (resposta bruta de API/OAI-PMH, hashes, timestamps)
- Registrar PRISMA-S de todas as buscas: fonte/plataforma, string, filtros, data, resultados, deduplicação, critérios

## Motores do Sistema

### Motor A: Descoberta & Verificação
- Descoberta de repositórios brasileiros
- Verificação de status de acesso aberto
- Registro de evidências

### Motor B: Triagem & Extração (Metadados)
- Triagem baseada em metadados e resumos
- Extração de informações relevantes

## Estrutura de Dados

O sistema produzirá e preencherá, progressivamente, um Cadastro Mestre de Repositórios Brasileiros em três CSVs:

A) `repositorios_brasileiros.csv` - Informações sobre repositórios identificados
B) `ies_sem_repo_ou_nao_oa.csv` - IES sem repositórios ou com acesso não aberto
C) `log_buscas_prisma_s.csv` - Registro completo das buscas realizadas seguindo PRISMA-S

## Princípios

1. **Coleta Responsável**: Evitar scraping agressivo; preferir APIs e OAI-PMH; respeitar robots.txt/ToS; rate limit, cache, retries e user-agent identificável
2. **Proveniência**: Salvar artefatos brutos (JSON/XML) e seus hashes. Qualquer assertiva "OA/fechado/presente no repo X" deve apontar para evidências registradas
3. **Reprodutibilidade**: Normalização e deduplicação devem ter modo determinístico; LLM só sugere e fica auditável
4. **Separação em Motores**: Pipelines executáveis independentes para diferentes funções