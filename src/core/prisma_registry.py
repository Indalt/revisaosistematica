"""
Registro PRISMA-S das buscas

Este módulo implementa:
- Registro completo das buscas realizadas seguindo diretrizes PRISMA-S
- Rastreabilidade das estratégias de busca
- Documentação das etapas de seleção e exclusão
"""

import os
import csv
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class SearchStrategy:
    """Representa uma estratégia de busca PRISMA-S"""
    id: str
    database_or_source: str
    search_terms: str
    filters: str
    date_performed: str
    results_count: int
    evidence_hash: str
    evidence_file: str


@dataclass
class SelectionStep:
    """Representa uma etapa de seleção/exclusão PRISMA-S"""
    id: str
    search_strategy_id: str
    step_description: str
    criteria: str
    records_screened: int
    records_excluded: int
    reasons_for_exclusion: str
    date_performed: str


@dataclass
class PRISMALogEntry:
    """Entrada completa de log PRISMA-S"""
    id: str
    search_strategy: SearchStrategy
    selection_steps: List[SelectionStep]
    final_included_count: int
    methodology_notes: str
    timestamp: str


class PRISMARegistry:
    """
    Sistema de registro PRISMA-S para rastreabilidade de buscas sistemáticas
    """
    
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = data_dir
        self.evidence_dir = os.path.join(data_dir, "evidence")
        self.logs_dir = os.path.join(data_dir, "logs")
        
        # Garantir que os diretórios existam
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.evidence_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        
        # Caminho do arquivo CSV para o log PRISMA-S
        self.prismas_log_csv = os.path.join(self.data_dir, "log_buscas_prisma_s.csv")
        
        # Inicializar arquivos CSV se não existirem
        self._initialize_csv_files()
    
    def _initialize_csv_files(self):
        """Inicializa o arquivo CSV com cabeçalhos padrão PRISMA-S"""
        
        # log_buscas_prisma_s.csv
        if not os.path.exists(self.prismas_log_csv):
            with open(self.prismas_log_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'fonte_plataforma', 'string_busca', 'filtros_aplicados',
                    'data_busca', 'resultados_encontrados', 'resultados_pos_deduplicacao',
                    'estrategia_deduplicacao', 'critérios_inclusao_exclusao',
                    'descricao_metodologia', 'hash_evidencia', 'arquivo_evidencia',
                    'passos_selecao', 'registros_incluidos_finais', 'notas_metodologicas'
                ])
    
    def save_raw_evidence(self, content: str, source: str) -> str:
        """
        Salva evidência bruta e retorna o caminho do arquivo
        
        Args:
            content: Conteúdo da evidência (JSON, XML, HTML, etc.)
            source: Fonte da evidência (URL ou nome do serviço)
            
        Returns:
            Caminho do arquivo de evidência salvo
        """
        # Gerar hash do conteúdo
        content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
        
        # Criar nome do arquivo baseado na fonte e hash
        if source.startswith(('http://', 'https://')):
            from urllib.parse import urlparse
            parsed_url = urlparse(source)
            domain = parsed_url.netloc.replace('.', '_')
        else:
            domain = source.replace('/', '_').replace(':', '_')
        
        filename = f"prisma_evidence_{domain}_{content_hash[:16]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        filepath = os.path.join(self.evidence_dir, filename)
        
        # Salvar conteúdo
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def register_search_strategy(self, 
                                 database_or_source: str,
                                 search_terms: str, 
                                 filters: str = "",
                                 results_count: int = 0,
                                 methodology_notes: str = "") -> str:
        """
        Registra uma estratégia de busca PRISMA-S
        
        Args:
            database_or_source: Nome da base de dados ou fonte
            search_terms: Termos de busca utilizados
            filters: Filtros aplicados durante a busca
            results_count: Número de resultados encontrados
            methodology_notes: Notas metodológicas adicionais
            
        Returns:
            ID único da estratégia de busca registrada
        """
        search_id = f"SEARCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(search_terms) % 10000}"
        
        # Salvar evidência da busca
        evidence_data = {
            "search_id": search_id,
            "database_or_source": database_or_source,
            "search_terms": search_terms,
            "filters": filters,
            "results_count": results_count,
            "timestamp": datetime.now().isoformat()
        }
        
        evidence_json = json.dumps(evidence_data, ensure_ascii=False, indent=2)
        evidence_file = self.save_raw_evidence(evidence_json, f"{database_or_source}_search")
        evidence_hash = hashlib.sha256(evidence_json.encode()).hexdigest()
        
        # Adicionar entrada ao CSV
        with open(self.prismas_log_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                search_id,
                database_or_source,
                search_terms,
                filters,
                datetime.now().strftime('%Y-%m-%d'),
                results_count,
                "",  # resultados_pos_deduplicacao
                "",  # estrategia_deduplicacao
                "",  # critérios_inclusao_exclusao
                methodology_notes,
                evidence_hash,
                evidence_file,
                "",  # passos_selecao
                "",  # registros_incluidos_finais
                ""   # notas_metodologicas
            ])
        
        return search_id
    
    def register_selection_step(self, 
                                search_strategy_id: str,
                                step_description: str,
                                criteria: str,
                                records_screened: int,
                                records_excluded: int,
                                reasons_for_exclusion: str = ""):
        """
        Registra uma etapa de seleção/exclusão na busca PRISMA-S
        
        Args:
            search_strategy_id: ID da estratégia de busca à qual esta etapa pertence
            step_description: Descrição da etapa (ex: "Screening by title and abstract")
            criteria: Critérios utilizados para inclusão/exclusão
            records_screened: Número de registros analisados nesta etapa
            records_excluded: Número de registros excluídos nesta etapa
            reasons_for_exclusion: Motivos para exclusão (se houver)
        """
        # Para esta implementação simplificada, atualizaremos o registro existente
        # com as informações da etapa de seleção
        
        temp_rows = []
        updated = False
        
        with open(self.prismas_log_csv, 'r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            headers = next(reader)
            temp_rows.append(headers)
            
            for row in reader:
                if row[0] == search_strategy_id:  # ID da coluna 0
                    # Decodificar etapas de seleção existentes
                    existing_steps = row[12] if len(row) > 12 else ""
                    if existing_steps:
                        existing_steps += "; "
                    
                    new_step = f"{step_description} (Incluídos: {records_screened-records_excluded}, Excluídos: {records_excluded}, Critérios: {criteria})"
                    row[12] = existing_steps + new_step
                    updated = True
                
                temp_rows.append(row)
        
        # Reescrever o arquivo com a atualização
        if updated:
            with open(self.prismas_log_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(temp_rows)
    
    def finalize_search_results(self, 
                               search_strategy_id: str,
                               final_included_count: int,
                               deduplication_strategy: str = "",
                               inclusion_exclusion_criteria: str = "",
                               methodology_notes: str = ""):
        """
        Finaliza os resultados de uma busca PRISMA-S após triagem e deduplicação
        
        Args:
            search_strategy_id: ID da estratégia de busca
            final_included_count: Contagem final de registros incluídos
            deduplication_strategy: Estratégia de deduplicação utilizada
            inclusion_exclusion_criteria: Critérios de inclusão e exclusão
            methodology_notes: Notas metodológicas finais
        """
        temp_rows = []
        updated = False
        
        with open(self.prismas_log_csv, 'r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            headers = next(reader)
            temp_rows.append(headers)
            
            for row in reader:
                if row[0] == search_strategy_id:  # ID da coluna 0
                    # Atualizar campos relevantes
                    row[6] = str(final_included_count)  # resultados_pos_deduplicacao
                    row[7] = deduplication_strategy  # estrategia_deduplicacao
                    row[8] = inclusion_exclusion_criteria  # criterios_inclusao_exclusao
                    row[14] = methodology_notes  # notas_metodologicas
                    
                    updated = True
                
                temp_rows.append(row)
        
        # Reescrever o arquivo com a atualização
        if updated:
            with open(self.prismas_log_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(temp_rows)
    
    def generate_prisma_flow_data(self) -> Dict[str, Any]:
        """
        Gera dados para criação de diagrama PRISMA
        
        Returns:
            Dicionário com dados organizados para diagrama PRISMA
        """
        flow_data = {
            "total_searches": 0,
            "total_records_identified": 0,
            "records_after_deduplication": 0,
            "records_screened": 0,
            "records_excluded": 0,
            "full_text_articles_assessed": 0,
            "articles_excluded_with_reasons": [],
            "included_studies": 0,
            "search_details": []
        }
        
        with open(self.prismas_log_csv, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                if row['id'] and row['id'].startswith('SEARCH_'):
                    flow_data["total_searches"] += 1
                    try:
                        identified = int(row.get('resultados_encontrados', 0) or 0)
                        flow_data["total_records_identified"] += identified
                        
                        pos_dedup = row.get('resultados_pos_deduplicacao', '')
                        if pos_dedup:
                            flow_data["records_after_deduplication"] += int(pos_dedup)
                        
                        # Adicionar detalhes da busca
                        flow_data["search_details"].append({
                            "source": row.get('fonte_plataforma', ''),
                            "search_terms": row.get('string_busca', ''),
                            "identified": identified,
                            "after_deduplication": pos_dedup,
                            "methodology": row.get('descricao_metodologia', '')
                        })
                    except ValueError:
                        # Caso os valores não sejam números válidos
                        continue
        
        return flow_data