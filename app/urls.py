from django.urls import path
from django.views.generic import TemplateView
from .views import *

urlpatterns = [
    #landing page 
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    
    #authication
    path('login', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),
    
    #admin actions
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    
    path('adminuser-management/', user_management, name='user_management'),
    path('admin/user/<int:user_id>/toggle-block/', toggle_user_block, name='toggle_user_block'),
    path('admin/user/<int:user_id>/delete/', delete_user, name='delete_user'),
    path('admin/user/<int:user_id>/view/', view_user_details, name='view_user_details'),
    path('admin/user/<int:user_id>/edit/', edit_user, name='edit_user'),
    
    path('admin/post-statistics/', post_statistics, name='post_statistics'),
    path('admin/toxic-monitoring/', toxic_monitoring, name='toxic_monitoring'),
    path('admin/post/<int:post_id>/view/', admin_view_post, name='admin_view_post'),
    path('admin/post/<int:post_id>/delete/', admin_delete_post, name='admin_delete_post'),
    path('admin/account-status/', account_status, name='account_status'),
    path('admin/audit-logs/', audit_logs, name='audit_logs'),
    
    # User Actions
    path('user/dashboard', user_dashboard, name='user_dashboard'),
    path("create-post/", create_post, name="create_post"),
    path("check-toxicity/", check_toxicity, name="check_toxicity"),
    path('my-posts/', my_posts, name='my_posts'),
    path('post/<int:post_id>/delete/', delete_my_post, name='delete_my_post'),
    path('post/<int:post_id>/view/', view_post, name='view_post'),
    
    path('toxicity-score/', toxicity_score, name='toxicity_score'),
    
    path('profile/', profile_view, name='profile'),
    path('profile/edit/', edit_profile, name='edit_profile'),
]
