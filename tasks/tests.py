from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from subscriptions.models import Plan, UserSubscription
from tasks.models import Project, Task

User = get_user_model()

class TaskFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', email='test@example.com', password='password123')
        self.client.force_authenticate(user=self.user)
        
        self.basic_plan = Plan.objects.create(name='Basic', slug='basic', price=0)
        self.pro_plan = Plan.objects.create(name='Pro', slug='pro', price=10)
        
        # Default to Basic
        UserSubscription.objects.create(user=self.user, plan=self.basic_plan)

    def test_basic_user_project_limit(self):
        # Create 1st project - Should succeed
        res = self.client.post('/api/tasks/projects/', {'name': 'Project 1'})
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        
        # Create 2nd project - Should fail
        res = self.client.post('/api/tasks/projects/', {'name': 'Project 2'})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_basic_user_task_limit(self):
        project = Project.objects.create(owner=self.user, name='Project 1')
        
        # Create 5 tasks - Should succeed
        for i in range(5):
            res = self.client.post('/api/tasks/tasks/', {'title': f'Task {i}', 'project': project.id})
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            
        # Create 6th task - Should fail
        res = self.client.post('/api/tasks/tasks/', {'title': 'Task 6', 'project': project.id})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pro_user_limits(self):
        # Upgrade to Pro
        self.user.is_pro = True
        self.user.save()
        
        # Create 2 projects - Should succeed
        self.client.post('/api/tasks/projects/', {'name': 'Project 1'})
        res = self.client.post('/api/tasks/projects/', {'name': 'Project 2'})
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        
        project = Project.objects.get(name='Project 1')
        
        # Create 6 tasks - Should succeed
        for i in range(6):
            res = self.client.post('/api/tasks/tasks/', {'title': f'Task {i}', 'project': project.id})
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_feature_gating(self):
        project = Project.objects.create(owner=self.user, name='Project 1')
        
        # Basic user trying to set due date - Should fail
        res = self.client.post('/api/tasks/tasks/', {
            'title': 'Task with Date', 
            'project': project.id,
            'due_date': '2025-01-01T12:00:00Z'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Upgrade to Pro
        self.user.is_pro = True
        self.user.save()
        
        # Pro user trying to set due date - Should succeed
        res = self.client.post('/api/tasks/tasks/', {
            'title': 'Task with Date', 
            'project': project.id,
            'due_date': '2025-01-01T12:00:00Z'
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
