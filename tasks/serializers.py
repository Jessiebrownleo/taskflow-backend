from rest_framework import serializers
from .models import Project, Task

class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = '__all__'
        read_only_fields = ('owner', 'created_at')

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.is_pro:
            if Project.objects.filter(owner=user).count() >= 1:
                raise serializers.ValidationError("Basic users can only create 1 project.")
        return attrs

class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = '__all__'
        read_only_fields = ('created_at',)

    def validate(self, attrs):
        user = self.context['request'].user
        project = attrs.get('project')
        
        # Check ownership or collaboration
        if project.owner != user and user not in project.collaborators.all():
             raise serializers.ValidationError("You do not have permission to add tasks to this project.")

        if not user.is_pro:
            # Check global task limit or per project? Requirement says "Max 5 tasks" (global implies per user, but usually per project makes more sense in context, but let's stick to "Basic User (free) Max 5 tasks")
            # Let's assume Global Limit for simplicity as per "Basic User (free) Max 5 tasks"
            # But wait, "Max 5 tasks" usually means total tasks.
            
            # Let's count all tasks in all projects owned by user
            user_projects = Project.objects.filter(owner=user)
            total_tasks = Task.objects.filter(project__in=user_projects).count()
            
            if total_tasks >= 5:
                raise serializers.ValidationError("Basic users can only create 5 tasks.")
            
            if attrs.get('due_date'):
                raise serializers.ValidationError("Basic users cannot set due dates.")
            
            if attrs.get('labels'):
                raise serializers.ValidationError("Basic users cannot use labels.")
        
        return attrs
