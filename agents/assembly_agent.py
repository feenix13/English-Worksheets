from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
import io
import os
from .base_agent import BaseAgent

class AssemblyAgent(BaseAgent):
    """PDF assembly agent for formatting worksheets"""
    
    def __init__(self):
        super().__init__("Assembly")
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor='darkblue'
        )
        
        # Subtitle style
        self.subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=10,
            alignment=TA_LEFT
        )
        
        # Passage style
        self.passage_style = ParagraphStyle(
            'PassageStyle',
            parent=self.styles['Normal'],
            fontSize=11,
            spaceAfter=15,
            alignment=TA_JUSTIFY,
            leftIndent=20,
            rightIndent=20
        )
        
        # Question style
        self.question_style = ParagraphStyle(
            'QuestionStyle',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=8,
            leftIndent=10
        )
        
        # Option style
        self.option_style = ParagraphStyle(
            'OptionStyle',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=4,
            leftIndent=30
        )
    
    def create_worksheet_pdf(self, worksheet: Dict[str, Any], student_data: Dict[str, Any]) -> bytes:
        """Create PDF worksheet from worksheet data"""
        
        # Create PDF buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, 
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)
        
        # Build content
        story = []
        
        # Header
        story.append(Paragraph("English Worksheet", self.title_style))
        story.append(Spacer(1, 12))
        
        # Student info
        student_info = f"""
        <b>Student Name:</b> {student_data.get('name', 'N/A')}<br/>
        <b>Student Number:</b> {student_data.get('student_number', 'N/A')}<br/>
        <b>Grade Level:</b> {worksheet.get('grade_level', 'N/A')}<br/>
        <b>Skill Focus:</b> {student_data.get('skill', 'N/A')}<br/>
        <b>Estimated Time:</b> {worksheet.get('estimated_time', '30 minutes')}
        """
        story.append(Paragraph(student_info, self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Curriculum objectives
        objectives = worksheet.get('curriculum_objectives', [])
        if objectives:
            story.append(Paragraph("Learning Objectives:", self.subtitle_style))
            for obj in objectives:
                story.append(Paragraph(f"• {obj}", self.styles['Normal']))
            story.append(Spacer(1, 15))
        
        # Reading passage
        passage_title = worksheet.get('passage_title', 'Reading Passage')
        story.append(Paragraph(passage_title, self.subtitle_style))
        
        passage_text = worksheet.get('passage_text', '')
        if passage_text:
            story.append(Paragraph(passage_text, self.passage_style))
        story.append(Spacer(1, 20))
        
        # Questions
        questions = worksheet.get('questions', [])
        if questions:
            story.append(Paragraph("Questions:", self.subtitle_style))
            
            for i, question in enumerate(questions, 1):
                # Question text
                q_text = f"<b>{i}. {question.get('question_text', '')}</b>"
                story.append(Paragraph(q_text, self.question_style))
                
                # Options for MCQ
                if question.get('question_type') == 'multiple_choice':
                    options = question.get('options', [])
                    for option in options:
                        opt_text = f"{option.get('letter', '')}. {option.get('text', '')}"
                        story.append(Paragraph(opt_text, self.option_style))
                
                story.append(Spacer(1, 10))
        
        # Build PDF
        doc.build(story)
        
        # Get PDF bytes
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
    
    def create_answer_key_pdf(self, worksheet: Dict[str, Any], student_data: Dict[str, Any]) -> bytes:
        """Create answer key PDF"""
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)
        
        story = []
        
        # Header
        story.append(Paragraph("Answer Key", self.title_style))
        story.append(Spacer(1, 12))
        
        # Student info
        student_info = f"""
        <b>Student:</b> {student_data.get('name', 'N/A')}<br/>
        <b>Worksheet:</b> {worksheet.get('passage_title', 'English Worksheet')}
        """
        story.append(Paragraph(student_info, self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Answers
        questions = worksheet.get('questions', [])
        if questions:
            story.append(Paragraph("Answer Key:", self.subtitle_style))
            
            for i, question in enumerate(questions, 1):
                # Question number and correct answer
                answer_text = f"<b>{i}.</b> {question.get('correct_answer', 'N/A')}"
                story.append(Paragraph(answer_text, self.question_style))
                
                # Show correct option for MCQ
                if question.get('question_type') == 'multiple_choice':
                    options = question.get('options', [])
                    correct_options = [opt for opt in options if opt.get('is_correct', False)]
                    if correct_options:
                        correct_letter = correct_options[0].get('letter', '')
                        story.append(Paragraph(f"Correct option: {correct_letter}", self.option_style))
                
                story.append(Spacer(1, 8))
        
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
    
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute PDF assembly"""
        worksheet = input_data.get('worksheet', {})
        student_data = input_data.get('student_data', {})
        include_answers = input_data.get('include_answers', False)
        
        try:
            # Create worksheet PDF
            worksheet_pdf = self.create_worksheet_pdf(worksheet, student_data)
            
            result = {
                'success': True,
                'worksheet_pdf': worksheet_pdf,
                'student_name': student_data.get('name', 'Unknown')
            }
            
            # Create answer key if requested
            if include_answers:
                answer_key_pdf = self.create_answer_key_pdf(worksheet, student_data)
                result['answer_key_pdf'] = answer_key_pdf
            
            self.log_execution(input_data, result, True)
            return result
            
        except Exception as e:
            self.logger.error(f"PDF assembly error: {e}")
            result = {
                'success': False,
                'error': str(e)
            }
            self.log_execution(input_data, result, False)
            return result