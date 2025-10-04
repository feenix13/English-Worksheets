import logging
from typing import Dict, Any, List, Optional
from .rag_agent import RAGAgent
from .advanced_rag_agent import AdvancedRAGAgent
from .generation_agent import GenerationAgent
from .critique_agent import CritiqueAgent
from .telemetry_agent import TelemetryAgent

class WorksheetOrchestrator:
    """Orchestrates the agentic workflow for worksheet generation"""
    
    def __init__(self, use_advanced_rag: bool = False):
        self.logger = logging.getLogger("orchestrator")
        self.rag_agent = AdvancedRAGAgent() if use_advanced_rag else RAGAgent()
        self.generation_agent = GenerationAgent()
        self.critique_agent = CritiqueAgent()
        self.telemetry_agent = TelemetryAgent()
        
        self.max_retries = 3
        self.execution_log = []
        self.use_advanced_rag = use_advanced_rag
    
    def log_step(self, step: str, agent: str, success: bool, data: Dict[str, Any]):
        """Log orchestration step for telemetry"""
        log_entry = {
            'step': step,
            'agent': agent,
            'success': success,
            'timestamp': None,  # Add timestamp in production
            'data_summary': {
                'input_keys': list(data.get('input', {}).keys()) if data.get('input') else [],
                'output_keys': list(data.get('output', {}).keys()) if data.get('output') else [],
                'error': data.get('error')
            }
        }
        self.execution_log.append(log_entry)
        
        status = "SUCCESS" if success else "FAILURE"
        self.logger.info(f"STEP {step} - {agent} - {status}")
    
    def reflect_act_observe(self, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Main orchestration loop with reflect→act→observe pattern"""
        
        # REFLECT: Analyze student needs
        self.logger.info("=== REFLECT PHASE ===")
        reflection = self._reflect_on_student_needs(student_data)
        
        attempt = 0
        while attempt < self.max_retries:
            attempt += 1
            self.logger.info(f"=== ACT PHASE (Attempt {attempt}) ===")
            
            try:
                # ACT: Execute generation pipeline
                result = self._execute_generation_pipeline(student_data, reflection)
                
                # OBSERVE: Evaluate results
                self.logger.info("=== OBSERVE PHASE ===")
                observation = self._observe_results(result)
                
                if observation['success']:
                    self.logger.info("Worksheet generation completed successfully")
                    return {
                        'success': True,
                        'worksheet': result['worksheet'],
                        'execution_log': self.execution_log,
                        'attempts': attempt,
                        'quality_score': observation.get('quality_score', 0)
                    }
                else:
                    self.logger.warning(f"Attempt {attempt} failed: {observation.get('reason')}")
                    if attempt < self.max_retries:
                        # Adjust strategy based on failure type
                        reflection = self._adjust_strategy(reflection, observation)
                    
            except Exception as e:
                self.logger.error(f"Attempt {attempt} error: {e}")
                if attempt >= self.max_retries:
                    break
        
        # All attempts failed
        return {
            'success': False,
            'error': 'Maximum retries exceeded',
            'execution_log': self.execution_log,
            'attempts': attempt
        }
    
    def _reflect_on_student_needs(self, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze student data to determine generation strategy"""
        
        skill = student_data.get('skill', 'Reading Comprehension')
        level = student_data.get('level', 'Medium')
        grade = student_data.get('grade', 'Grade 5')
        
        # Determine query strategy based on skill and level
        query_focus = {
            'Reading Comprehension': 'reading comprehension strategies and text analysis',
            'Grammar': 'grammar rules and sentence structure',
            'Writing': 'writing techniques and composition skills',
            'Language Function': 'language use and communication skills'
        }.get(skill, 'general English skills')
        
        # Adjust complexity based on level
        complexity_modifier = {
            'Low': 'basic and foundational',
            'Medium': 'intermediate and practical',
            'High': 'advanced and challenging'
        }.get(level, 'intermediate')
        
        reflection = {
            'primary_skill': skill,
            'student_level': level,
            'grade_level': grade,
            'query_strategy': f"{complexity_modifier} {query_focus}",
            'retrieval_k': 5 if level == 'High' else 3,
            'generation_temperature': 0.8 if level == 'Low' else 0.7
        }
        
        self.log_step("reflect", "orchestrator", True, {'output': reflection})
        return reflection
    
    def _execute_generation_pipeline(self, student_data: Dict[str, Any], reflection: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the main generation pipeline"""
        
        # Step 1: RAG Retrieval
        rag_input = {
            'query': reflection['query_strategy'],
            'grade': reflection['grade_level'],
            'skill': reflection['primary_skill'],
            'k': reflection['retrieval_k']
        }
        
        rag_result = self.rag_agent.execute(rag_input)
        self.log_step("retrieve", "rag", len(rag_result.get('context', [])) > 0, {
            'input': rag_input,
            'output': {'retrieved_count': rag_result.get('retrieved_count', 0)}
        })
        
        if not rag_result.get('context'):
            raise Exception("No relevant curriculum content retrieved")
        
        # Step 2: Content Generation
        gen_input = {
            'context': rag_result['context'],
            'student_data': {
                **student_data,
                'grade': reflection['grade_level'],
                'skill': reflection['primary_skill'],
                'level': reflection['student_level']
            }
        }
        
        gen_result = self.generation_agent.execute(gen_input)
        self.log_step("generate", "generation", gen_result.get('success', False), {
            'input': {'context_count': len(rag_result['context'])},
            'output': gen_result,
            'error': gen_result.get('error')
        })
        
        if not gen_result.get('success'):
            raise Exception(f"Generation failed: {gen_result.get('error')}")
        
        return {
            'worksheet': gen_result['worksheet'],
            'context': rag_result['context'],
            'generation_details': gen_result
        }
    
    def _observe_results(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate the quality of generated results"""
        
        critique_input = {
            'worksheet': result['worksheet'],
            'context': result['context']
        }
        
        critique_result = self.critique_agent.execute(critique_input)
        self.log_step("critique", "critique", critique_result.get('is_acceptable', False), {
            'input': critique_input,
            'output': critique_result
        })
        
        # Calculate quality score
        error_count = critique_result.get('error_count', 0)
        warning_count = critique_result.get('warning_count', 0)
        quality_score = max(0, 100 - (error_count * 20) - (warning_count * 5))
        
        observation = {
            'success': critique_result.get('is_acceptable', False),
            'quality_score': quality_score,
            'errors': critique_result.get('errors', []),
            'warnings': critique_result.get('warnings', []),
            'needs_revision': critique_result.get('needs_revision', False),
            'needs_regeneration': critique_result.get('needs_regeneration', False)
        }
        
        if not observation['success']:
            if observation['needs_regeneration']:
                observation['reason'] = 'Too many errors, needs complete regeneration'
            else:
                observation['reason'] = 'Minor issues detected, needs revision'
        
        return observation
    
    def _adjust_strategy(self, reflection: Dict[str, Any], observation: Dict[str, Any]) -> Dict[str, Any]:
        """Adjust generation strategy based on failure analysis"""
        
        errors = observation.get('errors', [])
        
        # Adjust based on error patterns
        if any('grounding' in error.lower() for error in errors):
            # Increase retrieval context
            reflection['retrieval_k'] = min(reflection['retrieval_k'] + 2, 8)
            
        if any('complex' in error.lower() or 'grade' in error.lower() for error in errors):
            # Simplify generation
            reflection['generation_temperature'] = max(reflection['generation_temperature'] - 0.1, 0.3)
            
        if any('question' in error.lower() for error in errors):
            # Focus more on question quality
            reflection['query_strategy'] += " with focus on clear question formulation"
        
        self.logger.info(f"Strategy adjusted: {reflection}")
        return reflection
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get summary of orchestration execution"""
        total_steps = len(self.execution_log)
        successful_steps = sum(1 for log in self.execution_log if log['success'])
        
        return {
            'total_steps': total_steps,
            'successful_steps': successful_steps,
            'success_rate': successful_steps / total_steps if total_steps > 0 else 0,
            'execution_log': self.execution_log
        }