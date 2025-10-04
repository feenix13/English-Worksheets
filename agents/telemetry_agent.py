import sqlite3
import json
import datetime
from typing import Dict, Any, List, Optional
from .base_agent import BaseAgent

class TelemetryAgent(BaseAgent):
    """Comprehensive logging and feedback collection agent"""
    
    def __init__(self, db_path: str = "data/audit_log.db"):
        super().__init__("Telemetry")
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database for audit logging"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS worksheet_generations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    student_name TEXT NOT NULL,
                    student_number TEXT,
                    skill_focus TEXT NOT NULL,
                    student_level TEXT NOT NULL,
                    grade_level TEXT NOT NULL,
                    success BOOLEAN NOT NULL,
                    attempts INTEGER NOT NULL,
                    generation_time_seconds REAL,
                    rag_algorithm TEXT,
                    retrieved_chunks INTEGER,
                    quality_score REAL,
                    errors TEXT,
                    curriculum_sources TEXT,
                    objectives_used TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS teacher_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    worksheet_id INTEGER,
                    teacher_rating INTEGER CHECK(teacher_rating >= 1 AND teacher_rating <= 5),
                    feedback_text TEXT,
                    regenerate_requested BOOLEAN DEFAULT FALSE,
                    improvement_suggestions TEXT,
                    FOREIGN KEY (worksheet_id) REFERENCES worksheet_generations (id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    metadata TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Database initialization error: {e}")
    
    def log_worksheet_generation(self, 
                               student_data: Dict[str, Any],
                               generation_result: Dict[str, Any],
                               execution_summary: Dict[str, Any]) -> int:
        """Log worksheet generation attempt"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Extract data
            timestamp = datetime.datetime.now().isoformat()
            student_name = student_data.get('name', 'Unknown')
            student_number = student_data.get('student_number', '')
            skill_focus = student_data.get('skill', '')
            student_level = student_data.get('level', '')
            grade_level = student_data.get('grade', '')
            
            success = generation_result.get('success', False)
            attempts = generation_result.get('attempts', 1)
            quality_score = generation_result.get('quality_score', 0)
            
            # Calculate generation time
            generation_time = execution_summary.get('total_time_seconds', 0)
            
            # Extract RAG info
            rag_info = execution_summary.get('rag_info', {})
            rag_algorithm = rag_info.get('algorithm', 'standard')
            retrieved_chunks = rag_info.get('retrieved_count', 0)
            
            # Extract errors
            errors = json.dumps(execution_summary.get('errors', []))
            
            # Extract curriculum sources
            sources = list(set([
                ctx.get('metadata', {}).get('source', '') 
                for ctx in rag_info.get('context', [])
            ]))
            curriculum_sources = json.dumps(sources)
            
            # Extract objectives
            objectives = list(set([
                ctx.get('objective', '') 
                for ctx in rag_info.get('context', [])
            ]))
            objectives_used = json.dumps(objectives)
            
            cursor.execute('''
                INSERT INTO worksheet_generations 
                (timestamp, student_name, student_number, skill_focus, student_level, 
                 grade_level, success, attempts, generation_time_seconds, rag_algorithm,
                 retrieved_chunks, quality_score, errors, curriculum_sources, objectives_used)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (timestamp, student_name, student_number, skill_focus, student_level,
                  grade_level, success, attempts, generation_time, rag_algorithm,
                  retrieved_chunks, quality_score, errors, curriculum_sources, objectives_used))
            
            worksheet_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            self.log_execution(student_data, {'worksheet_id': worksheet_id}, True)
            return worksheet_id
            
        except Exception as e:
            self.logger.error(f"Error logging worksheet generation: {e}")
            return -1
    
    def log_teacher_feedback(self, worksheet_id: int, rating: int, 
                           feedback_text: str = "", regenerate: bool = False,
                           suggestions: str = "") -> bool:
        """Log teacher feedback on generated worksheet"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            timestamp = datetime.datetime.now().isoformat()
            
            cursor.execute('''
                INSERT INTO teacher_feedback 
                (timestamp, worksheet_id, teacher_rating, feedback_text, 
                 regenerate_requested, improvement_suggestions)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (timestamp, worksheet_id, rating, feedback_text, regenerate, suggestions))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error logging teacher feedback: {e}")
            return False
    
    def log_system_metric(self, metric_name: str, value: float, metadata: Dict = None):
        """Log system performance metrics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            timestamp = datetime.datetime.now().isoformat()
            metadata_json = json.dumps(metadata or {})
            
            cursor.execute('''
                INSERT INTO system_metrics (timestamp, metric_name, metric_value, metadata)
                VALUES (?, ?, ?, ?)
            ''', (timestamp, metric_name, value, metadata_json))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Error logging system metric: {e}")
    
    def get_generation_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get generation statistics for the last N days"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cutoff_date = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat()
            
            # Success rate
            cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful,
                    AVG(attempts) as avg_attempts,
                    AVG(generation_time_seconds) as avg_time,
                    AVG(quality_score) as avg_quality
                FROM worksheet_generations 
                WHERE timestamp > ?
            ''', (cutoff_date,))
            
            stats = cursor.fetchone()
            
            # Skill distribution
            cursor.execute('''
                SELECT skill_focus, COUNT(*) as count
                FROM worksheet_generations 
                WHERE timestamp > ?
                GROUP BY skill_focus
            ''', (cutoff_date,))
            
            skill_dist = dict(cursor.fetchall())
            
            # Grade distribution
            cursor.execute('''
                SELECT grade_level, COUNT(*) as count
                FROM worksheet_generations 
                WHERE timestamp > ?
                GROUP BY grade_level
            ''', (cutoff_date,))
            
            grade_dist = dict(cursor.fetchall())
            
            conn.close()
            
            return {
                'total_generations': stats[0] or 0,
                'successful_generations': stats[1] or 0,
                'success_rate': (stats[1] / stats[0]) if stats[0] else 0,
                'avg_attempts': stats[2] or 0,
                'avg_generation_time': stats[3] or 0,
                'avg_quality_score': stats[4] or 0,
                'skill_distribution': skill_dist,
                'grade_distribution': grade_dist
            }
            
        except Exception as e:
            self.logger.error(f"Error getting generation stats: {e}")
            return {}
    
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute telemetry logging"""
        action = input_data.get('action', 'log_generation')
        
        if action == 'log_generation':
            worksheet_id = self.log_worksheet_generation(
                input_data.get('student_data', {}),
                input_data.get('generation_result', {}),
                input_data.get('execution_summary', {})
            )
            return {'success': worksheet_id > 0, 'worksheet_id': worksheet_id}
        
        elif action == 'log_feedback':
            success = self.log_teacher_feedback(
                input_data.get('worksheet_id', -1),
                input_data.get('rating', 3),
                input_data.get('feedback_text', ''),
                input_data.get('regenerate', False),
                input_data.get('suggestions', '')
            )
            return {'success': success}
        
        elif action == 'get_stats':
            stats = self.get_generation_stats(input_data.get('days', 30))
            return {'success': True, 'stats': stats}
        
        else:
            return {'success': False, 'error': 'Unknown action'}