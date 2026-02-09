"""
Motor B: Triagem & Extração (Metadados)

Este módulo implementa:
- Triagem baseada em metadados e resumos
- Extração de informações relevantes
- Verificação de status de acesso aberto com base em metadados
"""

import os
import csv
import json
import hashlib
import requests
from datetime import datetime
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse, urljoin
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from enum import Enum


class AccessStatus(Enum):
    """Enumeração para status de acesso"""
    OPEN_ACCESS = "OA"
    CLOSED_ACCESS = "Fechado"
    UNKNOWN = "Desconhecido"
    RESTRICTED = "Restrito"


@dataclass
class MetadataRecord:
    """Classe para representar um registro de metadados"""
    identifier: str
    title: str
    authors: List[str]
    abstract: str
    publication_date: str
    journal_title: str
    publisher: str
    doi: str
    url: str
    access_status: AccessStatus
    oa_evidence: str
    raw_metadata: str
    metadata_format: str
    language: str
    subjects: List[str]
    rights: str
    license: str
    evidence_file: str
    raw_response_hash: str


class MetadataExtractionEngine:
    """
    Motor de triagem e extração de metadados
    """
    
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = data_dir
        self.evidence_dir = os.path.join(data_dir, "evidence")
        
        # Garantir que os diretórios existam
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.evidence_dir, exist_ok=True)
    
    def extract_from_oai_pmh_record(self, record_xml: str, source_endpoint: str) -> Optional[MetadataRecord]:
        """
        Extrai metadados de um registro OAI-PMH
        
        Args:
            record_xml: String XML do registro OAI-PMH
            source_endpoint: Endpoint de origem do registro
            
        Returns:
            Objeto MetadataRecord com os metadados extraídos
        """
        try:
            root = ET.fromstring(record_xml)
            
            # Namespaces comuns em OAI-PMH
            namespaces = {
                'oai': 'http://www.openarchives.org/OAI/2.0/',
                'dc': 'http://purl.org/dc/elements/1.1/',
                'oaidc': 'http://www.openarchives.org/OAI/2.0/oai_dc/',
                'mods': 'http://www.loc.gov/mods/v3',
                'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
                'bib': 'http://bibserver.berkeley.edu/xmlElements/'
            }
            
            # Salvar evidência bruta
            evidence_file = self.save_raw_evidence(record_xml, source_endpoint)
            raw_hash = hashlib.sha256(record_xml.encode('utf-8')).hexdigest()
            
            # Extrair informações básicas do registro
            header = root.find('.//oai:header', namespaces)
            metadata = root.find('.//oai:metadata', namespaces)
            
            if metadata is None:
                return None
            
            # Determinar formato dos metadados
            metadata_format = "unknown"
            for child in metadata:
                metadata_format = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                break
            
            # Começar a extrair metadados
            record_id = ""
            if header is not None:
                identifier_elem = header.find('oai:identifier', namespaces)
                if identifier_elem is not None:
                    record_id = identifier_elem.text or ""
            
            # Tentar extrair títulos
            titles = self._extract_titles(metadata, namespaces)
            title = titles[0] if titles else ""
            
            # Tentar extrair autores
            authors = self._extract_authors(metadata, namespaces)
            
            # Tentar extrair resumo
            abstract = self._extract_abstract(metadata, namespaces)
            
            # Tentar extrair data de publicação
            pub_date = self._extract_publication_date(metadata, namespaces)
            
            # Tentar extrair outros campos
            journal_title = self._extract_journal_title(metadata, namespaces)
            publisher = self._extract_publisher(metadata, namespaces)
            doi = self._extract_doi(metadata, namespaces)
            url = self._extract_url(metadata, namespaces)
            
            # Determinar status de acesso
            access_status, oa_evidence = self._determine_access_status(metadata, namespaces, url)
            
            # Extrair outros campos opcionais
            language = self._extract_language(metadata, namespaces)
            subjects = self._extract_subjects(metadata, namespaces)
            rights = self._extract_rights(metadata, namespaces)
            license = self._extract_license(metadata, namespaces)
            
            # Criar e retornar o objeto MetadataRecord
            return MetadataRecord(
                identifier=record_id,
                title=title,
                authors=authors,
                abstract=abstract,
                publication_date=pub_date,
                journal_title=journal_title,
                publisher=publisher,
                doi=doi,
                url=url,
                access_status=access_status,
                oa_evidence=oa_evidence,
                raw_metadata=record_xml,
                metadata_format=metadata_format,
                language=language,
                subjects=subjects,
                rights=rights,
                license=license,
                evidence_file=evidence_file,
                raw_response_hash=raw_hash
            )
            
        except ET.ParseError as e:
            print(f"Erro ao parsear XML do registro: {str(e)}")
            return None
    
    def _extract_titles(self, metadata, namespaces) -> List[str]:
        """Extrai títulos de diferentes formatos de metadados"""
        titles = []
        
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:title', namespaces):
            if elem.text:
                titles.append(elem.text.strip())
        
        # Formato MODS
        for elem in metadata.findall('.//mods:titleInfo/mods:title', namespaces):
            if elem.text:
                titles.append(elem.text.strip())
        
        # Se nenhum título encontrado, tentar outros caminhos
        for elem in metadata.iter():
            if elem.tag.endswith('title') or elem.tag.endswith('Title'):
                if elem.text:
                    titles.append(elem.text.strip())
        
        return list(set(titles))  # Remover duplicatas
    
    def _extract_authors(self, metadata, namespaces) -> List[str]:
        """Extrai autores de diferentes formatos de metadados"""
        authors = []
        
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:creator', namespaces):
            if elem.text:
                authors.append(elem.text.strip())
        
        # Formato MODS
        for elem in metadata.findall('.//mods:name/mods:namePart[@type="personal"]', namespaces):
            if elem.text:
                authors.append(elem.text.strip())
        
        # Formato MODS alternativo
        for elem in metadata.findall('.//mods:name/mods:namePart', namespaces):
            if elem.text and elem.get('type') != 'date':
                authors.append(elem.text.strip())
        
        # Se nenhum autor encontrado, tentar outros caminhos
        for elem in metadata.iter():
            if elem.tag.endswith('author') or elem.tag.endswith('creator') or elem.tag.endswith('contributor'):
                if elem.text:
                    authors.append(elem.text.strip())
        
        return list(set(authors))
    
    def _extract_abstract(self, metadata, namespaces) -> str:
        """Extrai resumo de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:description', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato MODS
        for elem in metadata.findall('.//mods:abstract', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato Dublin Core alternativo
        for elem in metadata.findall('.//oaidc:description', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_publication_date(self, metadata, namespaces) -> str:
        """Extrai data de publicação de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:date', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato MODS
        for elem in metadata.findall('.//mods:originInfo/mods:dateIssued', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato Dublin Core alternativo
        for elem in metadata.findall('.//oaidc:date', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_journal_title(self, metadata, namespaces) -> str:
        """Extrai título do periódico de diferentes formatos de metadados"""
        # Formato MODS
        for elem in metadata.findall('.//mods:relatedItem[@type="host"]/mods:titleInfo/mods:title', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:source', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_publisher(self, metadata, namespaces) -> str:
        """Extrai editora de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:publisher', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato MODS
        for elem in metadata.findall('.//mods:originInfo/mods:publisher', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_doi(self, metadata, namespaces) -> str:
        """Extrai DOI de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:identifier', namespaces):
            if elem.text and ('doi' in elem.text.lower() or elem.text.startswith('10.')):
                doi = elem.text.strip()
                if doi.startswith('http') or doi.startswith('https'):
                    # Extrair apenas o DOI real da URL
                    if 'doi.org' in doi:
                        doi = doi.split('doi.org/')[-1]
                return doi
        
        # Formato MODS
        for elem in metadata.findall('.//mods:identifier[@type="doi"]', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_url(self, metadata, namespaces) -> str:
        """Extrai URL de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:identifier', namespaces):
            if elem.text and (elem.text.startswith('http') or elem.text.startswith('https')):
                return elem.text.strip()
        
        # Formato MODS
        for elem in metadata.findall('.//mods:location/mods:url', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato Dublin Core alternativo
        for elem in metadata.findall('.//oaidc:identifier', namespaces):
            if elem.text and (elem.text.startswith('http') or elem.text.startswith('https')):
                return elem.text.strip()
        
        return ""
    
    def _determine_access_status(self, metadata, namespaces, url: str) -> tuple[AccessStatus, str]:
        """Determina o status de acesso aberto do registro"""
        # Primeiro, verificar direto nos metadados
        # Formato Dublin Core
        rights_list = []
        for elem in metadata.findall('.//dc:rights', namespaces):
            if elem.text:
                rights_list.append(elem.text.strip().lower())
        
        # Formato MODS
        for elem in metadata.findall('.//mods:accessCondition', namespaces):
            if elem.text:
                rights_list.append(elem.text.strip().lower())
        
        # Verificar se contém termos indicativos de acesso aberto
        for rights in rights_list:
            if any(term in rights for term in ['open access', 'libre', 'free access', 'cc-', 'creative commons']):
                return AccessStatus.OPEN_ACCESS, f"Direitos indicam acesso aberto: {rights}"
            elif any(term in rights for term in ['closed access', 'closed', 'fechado']):
                return AccessStatus.CLOSED_ACCESS, f"Direitos indicam acesso fechado: {rights}"
            elif 'restricted' in rights:
                return AccessStatus.RESTRICTED, f"Direitos indicam acesso restrito: {rights}"
        
        # Se não houver indicação clara nos metadados, tentar inferir do URL
        if url:
            # Verificar se o URL parece ser de um repositório institucional brasileiro
            br_repo_domains = [
                'repositorio.', 'handle.', 'dspace.', 'lume.', 'ruc.', 'bdm.',
                'www.lume.', 'repositorio.', 'biblioteca.', 'periodicos.'
            ]
            
            for domain in br_repo_domains:
                if domain in url.lower():
                    # Fazer uma requisição para verificar se o conteúdo está acessível
                    try:
                        response = requests.head(url, timeout=10)
                        if response.status_code == 200:
                            return AccessStatus.OPEN_ACCESS, f"URL acessível de repositório institucional: {url}"
                        elif response.status_code in [401, 403]:
                            return AccessStatus.RESTRICTED, f"URL de repositório institucional com acesso restrito: {url}"
                        else:
                            return AccessStatus.UNKNOWN, f"URL de repositório identificado mas status desconhecido: {url}"
                    except requests.RequestException:
                        # Não foi possível verificar, retornar como desconhecido
                        pass
        
        return AccessStatus.UNKNOWN, "Não foi possível determinar o status de acesso a partir dos metadados"
    
    def _extract_language(self, metadata, namespaces) -> str:
        """Extrai idioma de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:language', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato MODS
        for elem in metadata.findall('.//mods:language/mods:languageTerm', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_subjects(self, metadata, namespaces) -> List[str]:
        """Extrai assuntos/decs de diferentes formatos de metadados"""
        subjects = []
        
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:subject', namespaces):
            if elem.text:
                subjects.append(elem.text.strip())
        
        # Formato MODS
        for elem in metadata.findall('.//mods:subject/mods:topic', namespaces):
            if elem.text:
                subjects.append(elem.text.strip())
        
        return list(set(subjects))
    
    def _extract_rights(self, metadata, namespaces) -> str:
        """Extrai direitos de diferentes formatos de metadados"""
        # Formato Dublin Core
        for elem in metadata.findall('.//dc:rights', namespaces):
            if elem.text:
                return elem.text.strip()
        
        # Formato MODS
        for elem in metadata.findall('.//mods:accessCondition', namespaces):
            if elem.text:
                return elem.text.strip()
        
        return ""
    
    def _extract_license(self, metadata, namespaces) -> str:
        """Extrai licença de diferentes formatos de metadados"""
        rights = self._extract_rights(metadata, namespaces)
        
        # Verificar se os direitos contêm uma licença Creative Commons
        if rights and 'creative commons' in rights.lower():
            return rights
        
        # Formato específico para licença
        for elem in metadata.iter():
            if 'license' in elem.tag.lower() and elem.text:
                return elem.text.strip()
        
        return ""
    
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
        parsed_url = urlparse(source)
        domain = parsed_url.netloc.replace('.', '_')
        filename = f"metadata_{domain}_{content_hash[:16]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml"
        
        filepath = os.path.join(self.evidence_dir, filename)
        
        # Salvar conteúdo
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def batch_extract_from_records(self, records: List[str], source_endpoint: str) -> List[MetadataRecord]:
        """
        Extrai metadados de múltiplos registros
        
        Args:
            records: Lista de strings XML dos registros
            source_endpoint: Endpoint de origem dos registros
            
        Returns:
            Lista de objetos MetadataRecord
        """
        extracted_records = []
        
        for record_xml in records:
            record = self.extract_from_oai_pmh_record(record_xml, source_endpoint)
            if record:
                extracted_records.append(record)
        
        return extracted_records