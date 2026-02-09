#!/usr/bin/env python3
"""
Sistema de Apoio a Revisões Sistemáticas (PRISMA 2020 + PRISMA-S)

Sistema local para apoiar revisões sistemáticas e mapeamentos (scoping) com foco em:
1) Descoberta e verificação de artigos/registros em repositórios (especialmente brasileiros)
2) Verificação de status de acesso (aberto vs fechado/pago, com evidência rastreável)
3) Registro PRISMA-S das buscas
4) Triagem e extração (primeiro por metadados/resumo)

Este é o ponto de entrada principal do sistema.
"""

import argparse
import sys
import os
from pathlib import Path

# Adicionar o diretório src ao path para importar módulos
sys.path.insert(0, str(Path(__file__).parent))

from core.repository_discovery import RepositoryDiscoveryEngine
from core.metadata_extraction import MetadataExtractionEngine
from core.prisma_registry import PRISMARegistry
from utils.llm_interface import LLMInterface


def main():
    parser = argparse.ArgumentParser(description='Sistema de Apoio a Revisões Sistemáticas')
    parser.add_argument('--mode', choices=['discovery', 'extraction', 'prisma', 'demo'], 
                       default='demo', help='Modo de operação do sistema')
    parser.add_argument('--data-dir', default='/workspace/data', 
                       help='Diretório para armazenamento de dados e evidências')
    parser.add_argument('--output-dir', default='/workspace/output',
                       help='Diretório para saída de resultados')
    
    args = parser.parse_args()
    
    # Criar diretórios necessários
    os.makedirs(args.data_dir, exist_ok=True)
    os.makedirs(args.output_dir, exist_ok=True)
    
    print("Inicializando Sistema de Apoio a Revisões Sistemáticas...")
    print(f"Modo de operação: {args.mode}")
    print(f"Diretório de dados: {args.data_dir}")
    print(f"Diretório de saída: {args.output_dir}")
    
    if args.mode == 'discovery':
        run_discovery_mode(args)
    elif args.mode == 'extraction':
        run_extraction_mode(args)
    elif args.mode == 'prisma':
        run_prisma_mode(args)
    elif args.mode == 'demo':
        run_demo_mode(args)


def run_discovery_mode(args):
    """Executa o modo de descoberta de repositórios"""
    print("\n=== Modo: Descoberta de Repositórios ===")
    
    # Inicializar o motor de descoberta
    discovery_engine = RepositoryDiscoveryEngine(data_dir=args.data_dir)
    
    print("Iniciando descoberta de repositórios brasileiros...")
    repositories = discovery_engine.discover_brazilian_repositories()
    
    print(f"Foram encontrados {len(repositories)} repositórios potenciais")
    
    # Registrar os repositórios encontrados
    for repo in repositories:
        if 'error' not in repo:  # Apenas registrar repositórios válidos
            discovery_engine.register_repository(repo)
            print(f"- {repo.get('nome_instituicao', 'N/A')} ({repo.get('url_repositorio', 'N/A')})")
    
    print("Descoberta concluída. Resultados salvos nos arquivos CSV.")


def run_extraction_mode(args):
    """Executa o modo de extração de metadados"""
    print("\n=== Modo: Extração de Metadados ===")
    
    # Inicializar o motor de extração
    extraction_engine = MetadataExtractionEngine(data_dir=args.data_dir)
    
    print("Motor de extração de metadados inicializado.")
    print("Este modo ainda está em desenvolvimento.")
    # A lógica completa de extração seria implementada aqui


def run_prisma_mode(args):
    """Executa o modo de registro PRISMA-S"""
    print("\n=== Modo: Registro PRISMA-S ===")
    
    # Inicializar o registrador PRISMA
    prisma_registry = PRISMARegistry(data_dir=args.data_dir)
    
    print("Registrador PRISMA-S inicializado.")
    print("Este modo ainda está em desenvolvimento.")
    # A lógica completa de registro PRISMA seria implementada aqui


def run_demo_mode(args):
    """Executa um demo completo do sistema"""
    print("\n=== Modo Demo: Demonstração Completa ===")
    
    # Inicializar todos os motores
    discovery_engine = RepositoryDiscoveryEngine(data_dir=args.data_dir)
    extraction_engine = MetadataExtractionEngine(data_dir=args.data_dir)
    prisma_registry = PRISMARegistry(data_dir=args.data_dir)
    llm_interface = LLMInterface(data_dir=args.data_dir)
    
    print("1. Demonstração: Descoberta de repositórios...")
    repositories = discovery_engine.discover_brazilian_repositories()
    print(f"   Encontrados {len([r for r in repositories if 'error' not in r])} repositórios válidos")
    
    # Registrar alguns repositórios
    valid_repos = [r for r in repositories if 'error' not in r][:3]  # Pegar os 3 primeiros
    for repo in valid_repos:
        discovery_engine.register_repository(repo)
    
    print("\n2. Demonstração: Registro PRISMA-S...")
    search_id = prisma_registry.register_search_strategy(
        database_or_source="Exemplo de Repositório",
        search_terms="ciência da computação educação",
        filters="tipo:artigo, ano:2020-2024",
        results_count=len(valid_repos),
        methodology_notes="Busca demonstrativa para fins de exemplo"
    )
    print(f"   Estratégia de busca registrada com ID: {search_id}")
    
    prisma_registry.register_selection_step(
        search_strategy_id=search_id,
        step_description="Triagem por título e resumo",
        criteria="Relevância temática",
        records_screened=len(valid_repos),
        records_excluded=1,
        reasons_for_exclusion="Fora do escopo principal"
    )
    
    prisma_registry.finalize_search_results(
        search_strategy_id=search_id,
        final_included_count=len(valid_repos)-1,
        deduplication_strategy="Comparação de DOI e título",
        inclusion_exclusion_criteria="Temática relevante para o estudo",
        methodology_notes="Resultados preliminares da busca"
    )
    
    print("\n3. Demonstração: Integração com LLM (simulada)...")
    llm_result = llm_interface.simple_prompt(
        model_name="gpt-4-turbo",
        prompt="Classifique o seguinte título como RELEVANTE ou NÃO RELEVANTE para o tema 'repositórios institucionais brasileiros': 'Desenvolvimento de Repositório Digital na Universidade Federal do ABC'",
        parameters={"temperature": 0.3}
    )
    print(f"   Interpretação do LLM: {llm_result.response[:100]}...")
    
    print("\n4. Demonstração: Extração de metadados (simulada)...")
    print("   Motor de extração de metadados inicializado com sucesso")
    
    print("\nDemo concluído! Todos os componentes do sistema foram exercitados.")
    print(f"\nArquivos de evidência foram salvos em: {os.path.join(args.data_dir, 'evidence')}")
    print(f"Logs do PRISMA estão disponíveis em: {args.data_dir}")
    
    # Gerar dados do fluxo PRISMA
    flow_data = prisma_registry.generate_prisma_flow_data()
    print(f"\nResumo PRISMA:")
    print(f"- Total de buscas registradas: {flow_data['total_searches']}")
    print(f"- Total de registros identificados: {flow_data['total_records_identified']}")
    print(f"- Registros após deduplicação: {flow_data['records_after_deduplication']}")


if __name__ == "__main__":
    main()