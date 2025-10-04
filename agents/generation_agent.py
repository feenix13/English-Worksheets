import json
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from .base_agent import BaseAgent

class MCQOption(BaseModel):
    """Multiple choice question option"""
    letter: str = Field(description="Option letter (A, B, C, D)")
    text: str = Field(description="Option text")
    is_correct: bool = Field(description="Whether this is the correct answer")

class Question(BaseModel):
    """Individual question structure"""
    question_number: int = Field(description="Question number")
    question_text: str = Field(description="The question text")
    question_type: str = Field(description="Type: multiple_choice, short_answer, etc.")
    options: List[MCQOption] = Field(default=[], description="MCQ options if applicable")
    correct_answer: str = Field(description="Correct answer or explanation")
    skill_focus: str = Field(description="Primary skill being tested")

class WorksheetContent(BaseModel):
    """Complete worksheet structure"""
    passage_title: str = Field(description="Title of the reading passage")
    passage_text: str = Field(description="Main reading passage text")
    grade_level: str = Field(description="Target grade level")
    curriculum_objectives: List[str] = Field(description="Curriculum objectives covered")
    questions: List[Question] = Field(description="List of questions")
    estimated_time: str = Field(description="Estimated completion time")

class GenerationAgent(BaseAgent):
    """GPT-powered content generation agent"""
    
    def __init__(self):
        super().__init__("Generation")
        self.llm = ChatOpenAI(
            model="gpt-4",
            temperature=0.7,
            max_tokens=2000
        )
    
    def create_system_prompt(self, grade: str, skill: str, objectives: List[str]) -> str:
        """Create system prompt for worksheet generation"""
        return f"""You are an expert English curriculum designer for Qatar's education system.

Your task is to create a personalized English worksheet for Grade {grade} students focusing on {skill}.

CURRICULUM OBJECTIVES TO ADDRESS:
{chr(10).join(f"- {obj}" for obj in objectives)}

REQUIREMENTS:
1. Create an engaging reading passage (150-300 words) appropriate for Grade {grade}
2. Generate 4-5 questions that test {skill} specifically
3. Include a mix of question types (multiple choice, short answer)
4. Ensure cultural relevance to Qatar/Middle East context
5. Use clear, age-appropriate language
6. Each MCQ must have exactly one correct answer
7. Provide detailed answer explanations

QUALITY STANDARDS:
- Reading level must match Grade {grade} (use simple vocabulary and sentence structures)
- Content should be engaging and culturally appropriate
- Questions should directly assess the target skill
- All answers must be grounded in the passage content

CRITICAL: Return ONLY a valid JSON object with these EXACT field names:
{{
  "passage_title": "Title of the reading passage",
  "passage_text": "The main reading passage text (150-300 words)",
  "grade_level": "{grade}",
  "curriculum_objectives": ["List of curriculum objectives"],
  "questions": [
    {{
      "question_number": 1,
      "question_text": "The question text",
      "question_type": "multiple_choice",
      "options": [
        {{"letter": "A", "text": "Option A text", "is_correct": true}},
        {{"letter": "B", "text": "Option B text", "is_correct": false}},
        {{"letter": "C", "text": "Option C text", "is_correct": false}}
      ],
      "correct_answer": "The correct answer explanation",
      "skill_focus": "{skill}"
    }}
  ],
  "estimated_time": "15-20 minutes"
}}

Do NOT include any text before or after the JSON. Return ONLY the JSON object."""

    def generate_worksheet(self, context: List[Dict], student_data: Dict[str, Any], 
                          generate_two_drafts: bool = True) -> Dict[str, Any]:
        """Generate worksheet content using RAG context with optional two-draft approach"""
        try:
            # Extract relevant information
            grade = student_data.get('grade', 'Grade 5')
            skill = student_data.get('skill', 'Reading Comprehension')
            objectives = [ctx.get('objective', '') for ctx in context if ctx.get('objective')]
            
            # Create context summary
            context_text = "\n\n".join([
                f"CURRICULUM CONTENT:\n{ctx.get('content', '')}"
                for ctx in context[:3]  # Use top 3 most relevant
            ])
            
            # Build messages
            system_prompt = self.create_system_prompt(grade, skill, objectives)
            
            human_prompt = f"""Based on the following curriculum context, create a worksheet:

{context_text}

STUDENT PROFILE:
- Grade Level: {grade}
- Target Skill: {skill}
- Performance Level: {student_data.get('level', 'Medium')}

Generate a complete worksheet following the JSON schema requirements."""

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            if generate_two_drafts:
                # Generate two drafts and select the best one
                draft1_response = self.llm.invoke(messages)
                draft2_response = self.llm.invoke(messages)
                
                # Parse both drafts
                draft1_result = self._parse_response(draft1_response, student_data)
                draft2_result = self._parse_response(draft2_response, student_data)
                
                # Select best draft based on success and quality indicators
                if draft1_result['success'] and draft2_result['success']:
                    # Both successful - choose based on content quality
                    draft1_questions = len(draft1_result['worksheet'].get('questions', []))
                    draft2_questions = len(draft2_result['worksheet'].get('questions', []))
                    draft1_passage_len = len(draft1_result['worksheet'].get('passage_text', ''))
                    draft2_passage_len = len(draft2_result['worksheet'].get('passage_text', ''))
                    
                    # Prefer draft with more questions and appropriate passage length
                    draft1_score = draft1_questions + (1 if 150 <= draft1_passage_len <= 300 else 0)
                    draft2_score = draft2_questions + (1 if 150 <= draft2_passage_len <= 300 else 0)
                    
                    selected_draft = draft1_result if draft1_score >= draft2_score else draft2_result
                    selected_draft['draft_selection'] = 'draft1' if draft1_score >= draft2_score else 'draft2'
                    selected_draft['both_drafts_successful'] = True
                    return selected_draft
                
                elif draft1_result['success']:
                    draft1_result['draft_selection'] = 'draft1'
                    draft1_result['both_drafts_successful'] = False
                    return draft1_result
                elif draft2_result['success']:
                    draft2_result['draft_selection'] = 'draft2'
                    draft2_result['both_drafts_successful'] = False
                    return draft2_result
                else:
                    # Both failed - return first with error info
                    draft1_result['draft_selection'] = 'both_failed'
                    draft1_result['both_drafts_successful'] = False
                    return draft1_result
            else:
                # Single draft generation
                response = self.llm.invoke(messages)
                result = self._parse_response(response, student_data)
                result['draft_selection'] = 'single'
                return result
            
        except Exception as e:
            self.logger.error(f"Generation error: {e}")
            return {
                'success': False,
                'error': str(e),
                'raw_response': None
            }
    
    def _parse_response(self, response, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse LLM response into worksheet format"""
        try:
                # Clean the response content
                content = response.content.strip()
                
                # Try to extract JSON if it's wrapped in markdown
                if '```json' in content:
                    start = content.find('```json') + 7
                    end = content.find('```', start)
                    if end != -1:
                        content = content[start:end].strip()
                elif '```' in content:
                    start = content.find('```') + 3
                    end = content.find('```', start)
                    if end != -1:
                        content = content[start:end].strip()
                
                # Find JSON object boundaries
                if content.startswith('{'):
                    # Find the matching closing brace
                    brace_count = 0
                    end_pos = 0
                    for i, char in enumerate(content):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end_pos = i + 1
                                break
                    if end_pos > 0:
                        content = content[:end_pos]
                
                worksheet_data = json.loads(content)
                
                # Handle nested structures (if GPT wraps in extra objects)
                if 'worksheet' in worksheet_data:
                    worksheet_data = worksheet_data['worksheet']
                elif 'Worksheet' in worksheet_data:
                    worksheet_data = worksheet_data['Worksheet']
                
                # Map common field variations to expected names
                field_mappings = {
                    'title': 'passage_title',
                    'worksheet_title': 'passage_title',
                    'Title': 'passage_title',
                    'text': 'passage_text',
                    'passage': 'passage_text',
                    'reading_passage': 'passage_text',
                    'Reading Passage': 'passage_text',
                    'grade': 'grade_level',
                    'Grade': 'grade_level',
                    'objectives': 'curriculum_objectives',
                    'time': 'estimated_time',
                    'duration': 'estimated_time'
                }
                
                # Apply field mappings
                for old_key, new_key in field_mappings.items():
                    if old_key in worksheet_data and new_key not in worksheet_data:
                        worksheet_data[new_key] = worksheet_data.pop(old_key)
                
                # Fix questions that are missing options for MCQ
                if 'questions' in worksheet_data:
                    for question in worksheet_data['questions']:
                        if question.get('question_type') == 'multiple_choice' and not question.get('options'):
                            # Create default options
                            question['options'] = [
                                {'letter': 'A', 'text': 'Option A', 'is_correct': True},
                                {'letter': 'B', 'text': 'Option B', 'is_correct': False},
                                {'letter': 'C', 'text': 'Option C', 'is_correct': False}
                            ]
                        elif not question.get('options'):
                            question['options'] = []
                
                # Validate with Pydantic
                worksheet = WorksheetContent(**worksheet_data)
                return {
                    'success': True,
                    'worksheet': worksheet.dict(),
                    'raw_response': response.content
                }
                
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            self.logger.warning(f"JSON parsing failed, using fallback: {e}")
            # Use fallback worksheet
            fallback_worksheet = {
                'passage_title': f"English Practice for {student_data.get('name', 'Student')}",
                'passage_text': "This is a sample reading passage. In Qatar, students learn English as an important skill for their future. Reading helps us understand the world around us and communicate with people from different countries. English is used in many jobs and helps people travel to different places.",
                'grade_level': student_data.get('grade', 'Grade 5'),
                'curriculum_objectives': [f"Practice {student_data.get('skill', 'English')} skills"],
                'questions': [
                    {
                        'question_number': 1,
                        'question_text': 'What is the main topic of this passage?',
                        'question_type': 'multiple_choice',
                        'options': [
                            {'letter': 'A', 'text': 'Learning English', 'is_correct': True},
                            {'letter': 'B', 'text': 'Playing games', 'is_correct': False},
                            {'letter': 'C', 'text': 'Eating food', 'is_correct': False}
                        ],
                        'correct_answer': 'Learning English',
                        'skill_focus': student_data.get('skill', 'Reading')
                    }
                ],
                'estimated_time': '15 minutes'
            }
            
            return {
                'success': True,
                'worksheet': fallback_worksheet,
                'raw_response': getattr(response, 'content', str(response)),
                'fallback_used': True
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Validation error: {e}",
                'raw_response': getattr(response, 'content', str(response))
            }
    
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute worksheet generation"""
        context = input_data.get('context', [])
        student_data = input_data.get('student_data', {})
        
        result = self.generate_worksheet(context, student_data)
        
        self.log_execution(input_data, result, result.get('success', False))
        return result