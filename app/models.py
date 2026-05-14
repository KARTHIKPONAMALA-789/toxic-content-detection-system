from django.db import models

# Create your models here.
class Users(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('user', 'User'),
    )
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('blocked', 'Blocked'),
    )
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=200)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    total_points = models.IntegerField(default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    profile_image = models.ImageField(upload_to='profiles/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "users"
        
    def __str__(self):
        return self.name


class Post(models.Model):
    TOXICITY_LEVEL = (
        ('low', 'Low Toxicity'),
        ('medium', 'Medium Toxicity'),
        ('high', 'High Toxicity'),
    )
    user = models.ForeignKey(Users, on_delete=models.CASCADE)
    text_content = models.TextField()
    image = models.ImageField(upload_to='posts/', null=True, blank=True)
    toxicity_score = models.FloatField()
    toxicity_level = models.CharField(max_length=20, choices=TOXICITY_LEVEL)
    points = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "posts"
        
    def __str__(self):
        return f"Post {self.id} - {self.user.name}"


class ToxicityLog(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    toxicity_level = models.CharField(max_length=20)
    points_added = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "toxicity_log"
        
    def __str__(self):
        return f"{self.user.name} - {self.points_added}"



