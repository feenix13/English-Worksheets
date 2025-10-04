from typing import Dict, Any, List
from .base_agent import BaseAgent
import re

class CritiqueAgent(BaseAgent):
    """Quality assurance agent for generated worksheets"""
    
    def __init__(self):
        super().__init__("Critique")
        self.min_passage_length = 100
        self.max_passage_length = 500
        self.required_question_count = 4
    
    def check_mcq_validity(self, questions: List[Dict]) -> List[str]:
        """Check if MCQ questions have exactly one correct answer"""
        errors = []
        
        for i, question in enumerate(questions):
            if question.get('question_type') == 'multiple_choice':
                options = question.get('options', [])
                correct_count = sum(1 for opt in options if opt.get('is_correct', False))
                
                if correct_count == 0:
                    errors.append(f"Question {i+1}: No correct answer marked")
                elif correct_count > 1:
                    errors.append(f"Question {i+1}: Multiple correct answers marked")
                
                if len(options) < 3:
                    errors.append(f"Question {i+1}: Insufficient options (need at least 3)")
        
        return errors
    
    def check_passage_quality(self, passage: str, grade: str) -> List[str]:
        """Check reading passage quality and grade appropriateness"""
        errors = []
        
        # Length check
        word_count = len(passage.split())
        if word_count < self.min_passage_length:
            errors.append(f"Passage too short: {word_count} words (minimum: {self.min_passage_length})")
        elif word_count > self.max_passage_length:
            errors.append(f"Passage too long: {word_count} words (maximum: {self.max_passage_length})")
        
        # Basic readability checks
        sentences = passage.split('.')
        avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
        
        # Grade-appropriate sentence length thresholds
        max_sentence_lengths = {
            'Grade 3': 12, 'Grade 4': 15, 'Grade 5': 18, 'Grade 6': 20
        }
        
        max_length = max_sentence_lengths.get(grade, 18)
        if avg_sentence_length > max_length:
            errors.append(f"Sentences too complex for {grade}: avg {avg_sentence_length:.1f} words (max: {max_length})")
        
        # Check for appropriate vocabulary (basic check)
        complex_words = re.findall(r'\b\w{10,}\b', passage)
        if len(complex_words) > word_count * 0.1:  # More than 10% complex words
            errors.append("Too many complex words for grade level")
        
        return errors
    
    def check_answer_grounding(self, questions: List[Dict], passage: str) -> List[str]:
        """Check if answers can be found in the passage"""
        errors = []
        
        for i, question in enumerate(questions):
            question_text = question.get('question_text', '').lower()
            correct_answer = question.get('correct_answer', '').lower()
            passage_lower = passage.lower()
            
            # Simple grounding check - look for key terms
            question_words = set(re.findall(r'\b\w+\b', question_text))
            answer_words = set(re.findall(r'\b\w+\b', correct_answer))
            passage_words = set(re.findall(r'\b\w+\b', passage_lower))
            
            # Check if key terms from question/answer appear in passage
            question_overlap = len(question_words & passage_words) / len(question_words) if question_words else 0
            answer_overlap = len(answer_words & passage_words) / len(answer_words) if answer_words else 0
            
            if question_overlap < 0.3:  # Less than 30% overlap
                errors.append(f"Question {i+1}: Poor grounding in passage (question)")
            
            if answer_overlap < 0.2:  # Less than 20% overlap
                errors.append(f"Question {i+1}: Answer not well-grounded in passage")
        
        return errors
    
    def check_curriculum_alignment(self, worksheet: Dict, objectives: List[str]) -> List[str]:
        """Check if worksheet aligns with curriculum objectives"""
        errors = []
        
        worksheet_objectives = worksheet.get('curriculum_objectives', [])
        
        if not worksheet_objectives:
            errors.append("No curriculum objectives specified")
        
        # Check if at least some objectives match the input
        if objectives:
            objective_match = any(
                any(obj_word in ws_obj.lower() for obj_word in obj.lower().split())
                for obj in objectives
                for ws_obj in worksheet_objectives
            )
            
            if not objective_match:
                errors.append("Worksheet objectives don't align with target curriculum")
        
        return errors
    
    def critique_worksheet(self, worksheet: Dict[str, Any], context: List[Dict]) -> Dict[str, Any]:
        """Perform comprehensive quality check"""
        errors = []
        warnings = []
        
        # Extract data
        passage = worksheet.get('passage_text', '')
        questions = worksheet.get('questions', [])
        grade = worksheet.get('grade_level', '')
        objectives = [ctx.get('objective', '') for ctx in context]
        
        # Run all checks
        errors.extend(self.check_mcq_validity(questions))
        errors.extend(self.check_passage_quality(passage, grade))
        errors.extend(self.check_answer_grounding(questions, passage))
        errors.extend(self.check_curriculum_alignment(worksheet, objectives))
        
        # Additional checks
        if len(questions) < self.required_question_count:
            errors.append(f"Insufficient questions: {len(questions)} (minimum: {self.required_question_count})")
        
        # Warnings for minor issues
        if not worksheet.get('passage_title'):
            warnings.append("Missing passage title")
        
        if not worksheet.get('estimated_time'):
            warnings.append("Missing estimated completion time")
        
        # Determine overall quality
        is_acceptable = len(errors) == 0
        needs_revision = len(errors) > 0 and len(errors) <= 3
        needs_regeneration = len(errors) > 3
        
        return {
            'is_acceptable': is_acceptable,
            'needs_revision': needs_revision,
            'needs_regeneration': needs_regeneration,
            'errors': errors,
            'warnings': warnings,
            'error_count': len(errors),
            'warning_count': len(warnings)
        }
    
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute worksheet critique"""
        worksheet = input_data.get('worksheet', {})
        context = input_data.get('context', [])
        
        result = self.critique_worksheet(worksheet, context)
        
        self.log_execution(input_data, result, result.get('is_acceptable', False))
        return result