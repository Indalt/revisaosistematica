"""
Motor A: Descoberta & Verificação de Repositórios

Este módulo implementa:
- Descoberta de repositórios brasileiros
- Verificação de status de acesso aberto
- Registro de evidências
"""

import os
import csv
import json
import hashlib
import requests
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse
import xml.etree.ElementTree as ET


class RepositoryDiscoveryEngine:
    """
    Motor de descoberta e verificação de repositórios brasileiros
    """
    
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = data_dir
        self.evidence_dir = os.path.join(data_dir, "evidence")
        
        # Garantir que os diretórios existam
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.evidence_dir, exist_ok=True)
        
        # Caminhos dos arquivos CSV
        self.repos_csv = os.path.join(self.data_dir, "repositorios_brasileiros.csv")
        self.ies_no_repo_csv = os.path.join(self.data_dir, "ies_sem_repo_ou_nao_oa.csv")
        self.search_log_csv = os.path.join(self.data_dir, "log_buscas_prisma_s.csv")
        
        # Criar arquivos CSV com cabeçalhos se não existirem
        self._initialize_csv_files()
    
    def _initialize_csv_files(self):
        """Inicializa os arquivos CSV com cabeçalhos padrão"""
        
        # repositorios_brasileiros.csv
        if not os.path.exists(self.repos_csv):
            with open(self.repos_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'nome_instituicao', 'sigla', 'tipo_instituicao', 
                    'url_repositorio', 'url_ies', 'status_acesso_aberto',
                    'data_descoberta', 'ultima_verificacao', 'evidencia_hash',
                    'evidencia_arquivo', 'descricao', 'endereco', 'contato'
                ])
        
        # ies_sem_repo_ou_nao_oa.csv
        if not os.path.exists(self.ies_no_repo_csv):
            with open(self.ies_no_repo_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'nome_instituicao', 'sigla', 'tipo_instituicao',
                    'url_ies', 'status_verificado', 'motivo_falta_repo',
                    'data_verificacao', 'evidencia_hash', 'evidencia_arquivo'
                ])
        
        # log_buscas_prisma_s.csv
        if not os.path.exists(self.search_log_csv):
            with open(self.search_log_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'fonte_plataforma', 'string_busca', 'filtros_aplicados',
                    'data_busca', 'resultados_encontrados', 'resultados_pos_deduplicacao',
                    'estrategia_deduplicacao', 'critérios_inclusao_exclusao',
                    'descricao_metodologia', 'hash_evidencia', 'arquivo_evidencia'
                ])
    
    def save_raw_evidence(self, content: str, source: str) -> str:
        """
        Salva evidência bruta e retorna o hash e caminho do arquivo
        
        Args:
            content: Conteúdo da evidência (JSON, XML, HTML, etc.)
            source: Fonte da evidência (URL ou nome do serviço)
            
        Returns:
            Caminho do arquivo de evidência salvo
        """
        # Gerar hash do conteúdo
        content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
        
        # Criar nome do arquivo baseado na fonte e hash
        parsed_url = urlparse(source)
        domain = parsed_url.netloc.replace('.', '_')
        filename = f"{domain}_{content_hash[:16]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        filepath = os.path.join(self.evidence_dir, filename)
        
        # Salvar conteúdo
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def check_oai_pmh_endpoint(self, endpoint_url: str) -> Dict:
        """
        Verifica se um endpoint OAI-PMH é válido e retorna informações sobre o repositório
        
        Args:
            endpoint_url: URL do endpoint OAI-PMH
            
        Returns:
            Dicionário com informações sobre o repositório
        """
        try:
            response = requests.get(f"{endpoint_url}?verb=Identify", timeout=30)
            response.raise_for_status()
            
            # Salvar evidência bruta
            evidence_file = self.save_raw_evidence(response.text, endpoint_url)
            
            # Parsear XML de resposta
            root = ET.fromstring(response.text)
            
            # Extrair informações do Identify
            namespace = {'oai': 'http://www.openarchives.org/OAI/2.0/'}
            
            info = {
                'repositoryName': None,
                ' baseURL': None,
                'protocolVersion': None,
                'adminEmail': [],
                'earliestDatestamp': None,
                'deletedRecord': None,
                'granularity': None,
                'identifier_scheme': None,
                'has_sample_search': False,
                'supports_sets': False,
                'supports_formats': [],
                'raw_response_hash': hashlib.sha256(response.text.encode()).hexdigest(),
                'evidence_file': evidence_file
            }
            
            # Extrair informações básicas
            identify_elem = root.find('.//oai:Identify', namespace)
            if identify_elem is not None:
                for child in identify_elem:
                    tag_name = child.tag.split('}')[-1]
                    if tag_name == 'adminEmail':
                        info['adminEmail'].append(child.text)
                    elif tag_name in info:
                        if tag_name == 'adminEmail':
                            continue  # Já tratado acima
                        info[tag_name] = child.text
                
                # Verificar se suporta verbos específicos
                # Checar se tem SampleSearch (não padrão OAI-PMH, mas usado por alguns sistemas)
                
                # Checar se suporta ListSets
                response_sets = requests.get(f"{endpoint_url}?verb=ListSets", timeout=30)
                if response_sets.status_code == 200:
                    try:
                        sets_root = ET.fromstring(response_sets.text)
                        if sets_root.find('.//oai:set', namespace) is not None:
                            info['supports_sets'] = True
                        # Salvar esta evidência também
                        self.save_raw_evidence(response_sets.text, f"{endpoint_url}?verb=ListSets")
                    except ET.ParseError:
                        pass  # Não suporta ListSets ou resposta inválida
                
                # Checar formatos suportados
                response_formats = requests.get(f"{endpoint_url}?verb=ListMetadataFormats", timeout=30)
                if response_formats.status_code == 200:
                    try:
                        formats_root = ET.fromstring(response_formats.text)
                        for format_elem in formats_root.findall('.//oai:metadataFormat', namespace):
                            prefix = format_elem.find('oai:metadataPrefix', namespace)
                            if prefix is not None:
                                info['supports_formats'].append(prefix.text)
                        # Salvar esta evidência também
                        self.save_raw_evidence(response_formats.text, f"{endpoint_url}?verb=ListMetadataFormats")
                    except ET.ParseError:
                        pass  # Não suporta ListMetadataFormats ou resposta inválida
            
            return info
            
        except requests.RequestException as e:
            # Em caso de erro, registrar evidência do erro
            error_content = f"Erro ao acessar {endpoint_url}: {str(e)}"
            evidence_file = self.save_raw_evidence(error_content, endpoint_url)
            
            return {
                'error': str(e),
                'raw_response_hash': None,
                'evidence_file': evidence_file
            }
        except ET.ParseError as e:
            # Erro ao parsear XML
            error_content = f"Erro ao parsear XML de {endpoint_url}: {str(e)}\nResposta: {response.text}"
            evidence_file = self.save_raw_evidence(error_content, endpoint_url)
            
            return {
                'error': f"XML inválido: {str(e)}",
                'raw_response_hash': hashlib.sha256(response.text.encode()).hexdigest() if response else None,
                'evidence_file': evidence_file
            }
    
    def discover_brazilian_repositories(self, search_terms: List[str] = None) -> List[Dict]:
        """
        Descobre repositórios brasileiros usando várias estratégias
        
        Args:
            search_terms: Termos de busca para encontrar repositórios
            
        Returns:
            Lista de dicionários com informações sobre repositórios encontrados
        """
        if search_terms is None:
            search_terms = ["repositório institucional", "digital library", "biblioteca digital", 
                           "teses", "dissertações", "theses", "academic repository"]
        
        repositories = []
        
        # Aqui iria a lógica de descoberta real
        # Por enquanto, vamos implementar uma versão básica que pesquisa endpoints conhecidos
        
        # Exemplos de possíveis endpoints OAI-PMH brasileiros
        possible_endpoints = [
            "https://repositorio.ufba.br/oai/request",
            "https://repositorio.unesp.br/oai/request",
            "https://repositorio.pucrs.br/oai/request",
            "https://repositorio.utfpr.edu.br/oai/request",
            "https://repositorio.unirio.br/oai/request",
            "https://repositorio.ufrgs.br/oai/request",
            "https://repositorio.unb.br/oai/request",
            "https://repositorio.ufscar.br/oai/request",
            "https://repositorio.ufpr.br/oai/request",
            "https://repositorio.unifesp.br/oai/request",
            "https://repositorio.unesp.br/oai/request",
            "https://repositorio.unimontes.br/oai/request",
            "https://repositorio.ufvjm.edu.br/oai/request",
            "https://repositorio.cefetmg.br/oai/request",
            "https://repositorio.ufsj.edu.br/oai/request",
            "https://repositorio.unifei.edu.br/oai/request",
            "https://repositorio.upf.br/oai/request",
            "https://repositorio.uniasselvi.com.br/oai/request",
            "https://repositorio.unisul.br/oai/request",
            "https://repositorio.unilasalle.edu.br/oai/request",
            "https://repositorio.unicruz.edu.br/oai/request",
            "https://repositorio.unipampa.edu.br/oai/request",
            "https://repositorio.ufpel.edu.br/oai/request",
            "https://repositorio.ufsm.br/oai/request",
            "https://repositorio.unisc.br/oai/request",
            "https://repositorio.furg.br/oai/request",
            "https://repositorio.univates.br/oai/request",
            "https://repositorio.udesc.br/oai/request",
            "https://repositorio.ufsc.br/oai/request",
            "https://repositorio.utfpr.edu.br/oai/request",
            "https://repositorio.ucs.br/oai/request",
            "https://repositorio.urca.br/oai/request",
            "https://repositorio.ufc.br/oai/request",
            "https://repositorio.ufpb.br/oai/request",
            "https://repositorio.ufpe.br/oai/request",
            "https://repositorio.ufs.br/oai/request",
            "https://repositorio.uefs.br/oai/request",
            "https://repositorio.uesc.br/oai/request",
            "https://repositorio.uneb.br/oai/request",
            "https://repositorio.ufba.br/oai/request",
            "https://repositorio.unila.edu.br/oai/request",
            "https://repositorio.utfpr.edu.br/oai/request",
            "https://repositorio.ufma.br/oai/request",
            "https://repositorio.ufmt.br/oai/request",
            "https://repositorio.unemat.br/oai/request",
            "https://repositorio.unifap.br/oai/request",
            "https://repositorio.univasf.edu.br/oai/request",
            "https://repositorio.ufac.br/oai/request",
            "https://repositorio.ufpa.br/oai/request",
            "https://repositorio.ufra.edu.br/oai/request",
            "https://repositorio.ufrrj.br/oai/request",
            "https://repositorio.ufv.br/oai/request",
            "https://repositorio.ccs.ufmg.br/oai/request",
            "https://repositorio.ufmg.br/oai/request",
            "https://repositorio.ufu.br/oai/request",
            "https://repositorio.fcfm.boun.edu.tr/oai/request",  # Exemplo de não-brasileiro
        ]
        
        for endpoint in possible_endpoints:
            print(f"Verificando endpoint: {endpoint}")
            repo_info = self.check_oai_pmh_endpoint(endpoint)
            
            if 'error' not in repo_info:
                repo_data = {
                    'url_repositorio': endpoint,
                    'nome_instituicao': repo_info.get('repositoryName', ''),
                    'baseURL': repo_info.get('baseURL', ''),
                    'protocolVersion': repo_info.get('protocolVersion', ''),
                    'adminEmail': ', '.join(repo_info.get('adminEmail', [])),
                    'earliestDatestamp': repo_info.get('earliestDatestamp', ''),
                    'deletedRecord': repo_info.get('deletedRecord', ''),
                    'granularity': repo_info.get('granularity', ''),
                    'supports_sets': repo_info.get('supports_sets', False),
                    'supports_formats': ', '.join(repo_info.get('supports_formats', [])),
                    'evidence_file': repo_info['evidence_file'],
                    'raw_response_hash': repo_info['raw_response_hash']
                }
                repositories.append(repo_data)
        
        return repositories
    
    def register_repository(self, repo_data: Dict):
        """
        Registra um repositório encontrado nos arquivos CSV
        
        Args:
            repo_data: Dicionário com dados do repositório
        """
        with open(self.repos_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Preparar linha com base nos dados do repositório
            row = [
                '',  # id (será gerado automaticamente)
                repo_data.get('nome_instituicao', ''),
                '',  # sigla
                '',  # tipo_instituicao
                repo_data.get('url_repositorio', ''),
                '',  # url_ies (a ser preenchido posteriormente)
                '',  # status_acesso_aberto (a ser verificado)
                datetime.now().strftime('%Y-%m-%d'),
                datetime.now().strftime('%Y-%m-%d'),
                repo_data.get('raw_response_hash', ''),
                repo_data.get('evidence_file', ''),
                '',  # descricao
                '',  # endereco
                ''   # contato
            ]
            
            writer.writerow(row)
    
    def log_search_prisma_s(self, search_params: Dict):
        """
        Registra uma busca seguindo diretrizes PRISMA-S
        
        Args:
            search_params: Parâmetros da busca realizada
        """
        with open(self.search_log_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Preparar linha com base nos parâmetros da busca
            row = [
                '',  # id (será gerado automaticamente)
                search_params.get('fonte_plataforma', ''),
                search_params.get('string_busca', ''),
                search_params.get('filtros_aplicados', ''),
                search_params.get('data_busca', datetime.now().strftime('%Y-%m-%d')),
                search_params.get('resultados_encontrados', ''),
                search_params.get('resultados_pos_deduplicacao', ''),
                search_params.get('estrategia_deduplicacao', ''),
                search_params.get('critérios_inclusao_exclusao', ''),
                search_params.get('descricao_metodologia', ''),
                search_params.get('hash_evidencia', ''),
                search_params.get('arquivo_evidencia', '')
            ]
            
            writer.writerow(row)