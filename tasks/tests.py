from django.test import TestCase
from .scoring import calculate_task_score, detect_cycle

class ScoringTests(TestCase):
    def test_basic_score(self):
        t = {'title':'A','due_date':'2025-12-01','importance':8,'estimated_hours':2}
        score, explain = calculate_task_score(t, all_tasks=[t])
        self.assertIsInstance(score, float)
        self.assertIn('Importance', explain)

    def test_overdue_boost(self):
        t = {'title':'B','due_date':'2000-01-01','importance':5,'estimated_hours':3}
        score, _ = calculate_task_score(t, all_tasks=[t])
        self.assertGreater(score, 50)

    def test_cycle_detection(self):
        tasks = [
            {'id': '1', 'title':'1', 'dependencies':['2']},
            {'id': '2', 'title':'2', 'dependencies':['1']}
        ]
        self.assertTrue(detect_cycle(tasks))
# tests commit 
# tests commit 
