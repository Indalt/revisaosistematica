"""
Interface para integração com LLMs no sistema de revisão sistemática

Este módulo implementa:
- Interface padronizada para diferentes modelos de linguagem
- Registro de todas as interações com LLMs para auditoria
- Armazenamento de prompts, respostas e metadados
"""

import os
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import time


@dataclass
class LLMInteraction:
    """Representa uma interação completa com um modelo de linguagem"""
    interaction_id: str
    model_name: str
    prompt: str
    response: str
    parameters: Dict[str, Any]
    timestamp: str
    processing_time: float
    evidence_file: str
    raw_request: Dict[str, Any]
    raw_response: Dict[str, Any]


class LLMInterface:
    """
    Interface para integração com modelos de linguagem (LLMs)
    Todas as interações são registradas para fins de auditoria e reprodutibilidade
    """
    
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = data_dir
        self.llm_logs_dir = os.path.join(data_dir, "llm_logs")
        self.evidence_dir = os.path.join(data_dir, "evidence")
        
        # Garantir que os diretórios existam
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.llm_logs_dir, exist_ok=True)
        os.makedirs(self.evidence_dir, exist_ok=True)
    
    def _save_interaction_evidence(self, interaction_data: Dict) -> str:
        """
        Salva evidência de interação com LLM
        
        Args:
            interaction_data: Dados completos da interação
            
        Returns:
            Caminho do arquivo de evidência salvo
        """
        # Gerar hash do conteúdo principal
        content_to_hash = f"{interaction_data['model_name']}|{interaction_data['prompt']}|{interaction_data['response']}"
        content_hash = hashlib.sha256(content_to_hash.encode('utf-8')).hexdigest()
        
        filename = f"llm_interaction_{content_hash[:16]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(self.evidence_dir, filename)
        
        # Salvar conteúdo
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(interaction_data, f, ensure_ascii=False, indent=2)
        
        return filepath
    
    def log_interaction(self, 
                       model_name: str,
                       prompt: str, 
                       response: str,
                       parameters: Dict[str, Any],
                       raw_request: Dict[str, Any],
                       raw_response: Dict[str, Any],
                       processing_time: float) -> str:
        """
        Registra uma interação com LLM para auditoria
        
        Args:
            model_name: Nome do modelo utilizado
            prompt: Prompt enviado ao modelo
            response: Resposta recebida do modelo
            parameters: Parâmetros utilizados na chamada
            raw_request: Requisição bruta enviada
            raw_response: Resposta bruta recebida
            processing_time: Tempo de processamento em segundos
            
        Returns:
            ID da interação registrada
        """
        interaction_id = f"LLM_INT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(prompt) % 10000}"
        
        interaction_data = {
            "interaction_id": interaction_id,
            "model_name": model_name,
            "prompt": prompt,
            "response": response,
            "parameters": parameters,
            "timestamp": datetime.now().isoformat(),
            "processing_time": processing_time,
            "raw_request": raw_request,
            "raw_response": raw_response
        }
        
        evidence_file = self._save_interaction_evidence(interaction_data)
        interaction_data["evidence_file"] = evidence_file
        
        # Salvar também no log específico de LLMs
        llm_log_file = os.path.join(self.llm_logs_dir, f"{model_name.replace('/', '_')}_interactions.jsonl")
        
        with open(llm_log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(interaction_data, ensure_ascii=False) + '\n')
        
        return interaction_id
    
    def simple_prompt(self, 
                     model_name: str, 
                     prompt: str, 
                     parameters: Optional[Dict[str, Any]] = None) -> LLMInteraction:
        """
        Método simplificado para envio de prompts a LLMs (simulado)
        Na implementação real, este método integraria com APIs como OpenAI, Anthropic, etc.
        
        Args:
            model_name: Nome do modelo a ser utilizado
            prompt: Prompt a ser enviado
            parameters: Parâmetros adicionais para o modelo
            
        Returns:
            Objeto LLMInteraction com os detalhes da interação
        """
        if parameters is None:
            parameters = {}
        
        # Simular tempo de processamento
        start_time = time.time()
        
        # Simular resposta do modelo (na implementação real, seria uma chamada à API)
        simulated_response = self._simulate_llm_response(model_name, prompt)
        
        processing_time = time.time() - start_time
        
        # Dados simulados de requisição e resposta
        raw_request = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "parameters": parameters
        }
        
        raw_response = {
            "choices": [{"message": {"content": simulated_response}}],
            "usage": {"prompt_tokens": len(prompt.split()), "completion_tokens": len(simulated_response.split())}
        }
        
        interaction_id = self.log_interaction(
            model_name=model_name,
            prompt=prompt,
            response=simulated_response,
            parameters=parameters,
            raw_request=raw_request,
            raw_response=raw_response,
            processing_time=processing_time
        )
        
        return LLMInteraction(
            interaction_id=interaction_id,
            model_name=model_name,
            prompt=prompt,
            response=simulated_response,
            parameters=parameters,
            timestamp=datetime.now().isoformat(),
            processing_time=processing_time,
            evidence_file="",  # Será preenchido pelo log_interaction
            raw_request=raw_request,
            raw_response=raw_response
        )
    
    def _simulate_llm_response(self, model_name: str, prompt: str) -> str:
        """
        Simula uma resposta de LLM - na implementação real, isso seria substituído
        por chamadas reais às APIs de LLM
        
        Args:
            model_name: Nome do modelo (para simulação específica)
            prompt: Prompt recebido
            
        Returns:
            Resposta simulada
        """
        # Esta função simula uma resposta - na prática, conectaria-se a APIs reais
        if "classificar" in prompt.lower() or "classify" in prompt.lower():
            return "Classificação sugerida: RELEVANTE. Justificativa: O conteúdo do registro está alinhado com os critérios definidos."
        elif "extrair" in prompt.lower() or "extract" in prompt.lower():
            return "Dados extraídos: [Informações relevantes extraídas do texto fornecido]"
        elif "resumo" in prompt.lower() or "summarize" in prompt.lower():
            return "Resumo: O texto apresenta informações sobre..."
        else:
            return f"Resposta simulada para o modelo {model_name}. Prompt recebido: {prompt[:100]}..."
    
    def get_interaction_history(self, model_name: Optional[str] = None) -> List[LLMInteraction]:
        """
        Recupera histórico de interações com LLMs
        
        Args:
            model_name: Filtrar por nome específico do modelo (opcional)
            
        Returns:
            Lista de interações registradas
        """
        interactions = []
        
        # Este método seria implementado para ler do banco de dados/logs
        # Por enquanto, retorna uma lista vazia
        # Na implementação completa, leria os arquivos JSON salvos
        
        return interactions