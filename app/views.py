import json
from django.shortcuts import render,redirect, get_object_or_404
from .models import *
from django.db.models import Count, Sum, Q
from django.http import JsonResponse
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.contrib import messages
from datetime import datetime, timedelta


# Create your views here.
def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")
        
        print(username,  email,
                    password,
                    confirm_password,)
        
        if password != confirm_password:
            return render(request, "index.html", {"msg": "Password and Confirm Password do not match"})
        
        if Users.objects.filter(email=email).exists():
            return render(request, "index.html", {"msg": "Email already registered"})
        
        Users.objects.create(
            name=username,
            email=email,
            role='user',
            password=password,
            status="active"
        )
        return render(request, "index.html", {"msg": "Registration successful. Please login."})
    return redirect('/')


def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        
        if email == "admin@gmail.com" and password == "admin":
            request.session['email'] = email
            request.session['role'] = "admin"
            return redirect('admin_dashboard')
        
        user = Users.objects.filter(email=email, password=password).first()
        if user:
            
            if user.status == "blocked":
                return render(request, "index.html", {"msg": "Your account is blocked."})
            
            request.session['email'] = user.email
            request.session['role'] = "user"
            request.session['user_id'] = user.id
            return redirect('user_dashboard')
        else:
            return render(request, "index.html", {"msg": "Invalid email or password"})
    return redirect('/')


def logout_view(request):
    request.session.flush()
    return redirect('/')


#admin actions
def admin_dashboard(request):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return redirect('/')
    
    total_users = Users.objects.filter(role='user').count()
    active_users = Users.objects.filter(role='user', status='active').count()
    blocked_users = Users.objects.filter(role='user', status='blocked').count()
    
    total_posts = Post.objects.count()
    
    low_toxicity_posts = Post.objects.filter(toxicity_level='low').count()
    medium_toxicity_posts = Post.objects.filter(toxicity_level='medium').count()
    high_toxicity_posts = Post.objects.filter(toxicity_level='high').count()
    safe_posts = Post.objects.filter(toxicity_level='safe').count()
    
    total_toxic_posts = low_toxicity_posts + medium_toxicity_posts + high_toxicity_posts
    
    toxic_percentage = round((total_toxic_posts / total_posts * 100) if total_posts > 0 else 0, 1)
    blocked_percentage = round((blocked_users / total_users * 100) if total_users > 0 else 0, 1)
    
    last_month = datetime.now() - timedelta(days=30)
    
    users_last_month = Users.objects.filter(role='user', created_at__lte=last_month).count()
    posts_last_month = Post.objects.filter(created_at__lte=last_month).count()
    toxic_last_month = Post.objects.filter(
        toxicity_level__in=['medium', 'high'], 
        created_at__lte=last_month
    ).count()
    blocked_last_month = Users.objects.filter(role='user', status='blocked', created_at__lte=last_month).count()
    
    user_growth = ((total_users - users_last_month) / users_last_month * 100) if users_last_month > 0 else 0
    post_growth = ((total_posts - posts_last_month) / posts_last_month * 100) if posts_last_month > 0 else 0
    toxic_growth = ((total_toxic_posts - toxic_last_month) / toxic_last_month * 100) if toxic_last_month > 0 else 0
    blocked_growth = ((blocked_users - blocked_last_month) / blocked_last_month * 100) if blocked_last_month > 0 else 0
    
    new_users_this_month = Users.objects.filter(role='user', created_at__gte=last_month).count()
    
    avg_posts_per_user = round(total_posts / total_users, 1) if total_users > 0 else 0
    
    total_points = Users.objects.filter(role='user').aggregate(Sum('total_points'))['total_points__sum'] or 0
    
    last_7_days = []
    for i in range(6, -1, -1):
        date = datetime.now().date() - timedelta(days=i)
        count = Post.objects.filter(created_at__date=date).count()
        last_7_days.append({
            'label': date.strftime('%a'),
            'count': count
        })
    
    recent_users_with_stats = []
    for user in Users.objects.filter(role='user').order_by('-created_at')[:5]:
        post_count = Post.objects.filter(user=user).count()
        recent_users_with_stats.append({
            'user': user,
            'post_count': post_count
        })
    
    recent_toxic_posts = Post.objects.filter(
        toxicity_level__in=['medium', 'high']
    ).select_related('user').order_by('-created_at')[:5]
    
    recent_activities = []
    
    for post in Post.objects.select_related('user').order_by('-created_at')[:3]:
        recent_activities.append({
            'type': 'post' if post.toxicity_level == 'safe' else 'toxic',
            'description': f'{post.user.name} created a new post',
            'time': post.created_at.strftime('%H:%M %p'),
            'points': post.points if post.toxicity_level != 'safe' else 0
        })
    
    for user in Users.objects.filter(role='user', status='blocked').order_by('-created_at')[:2]:
        recent_activities.append({
            'type': 'block',
            'description': f'{user.name} was blocked',
            'time': user.created_at.strftime('%H:%M %p'),
            'status': 'Blocked'
        })
    
    for user in Users.objects.filter(role='user').order_by('-created_at')[:2]:
        recent_activities.append({
            'type': 'user',
            'description': f'{user.name} registered',
            'time': user.created_at.strftime('%H:%M %p'),
            'status': 'New'
        })
    
    recent_activities = sorted(recent_activities, key=lambda x: x['time'], reverse=True)[:5]
    
    low_toxicity_percentage = (low_toxicity_posts / total_posts * 360) if total_posts > 0 else 0
    medium_toxicity_percentage = low_toxicity_percentage + (medium_toxicity_posts / total_posts * 360) if total_posts > 0 else 0
    
    context = {
        # Stats cards
        'total_users': total_users,
        'active_users': active_users,
        'blocked_users': blocked_users,
        'total_posts': total_posts,
        'total_toxic_posts': total_toxic_posts,
        'total_points': total_points,
        
        # Toxicity breakdown
        'low_toxicity_posts': low_toxicity_posts,
        'medium_toxicity_posts': medium_toxicity_posts,
        'high_toxicity_posts': high_toxicity_posts,
        'safe_posts': safe_posts,
        
        # Percentages
        'toxic_percentage': toxic_percentage,
        'blocked_percentage': blocked_percentage,
        
        # Growth percentages
        'user_growth_percentage': round(user_growth, 1),
        'post_growth_percentage': round(post_growth, 1),
        'toxic_growth_percentage': round(toxic_growth, 1),
        'blocked_growth_percentage': round(blocked_growth, 1),
        
        # Additional stats
        'new_users_this_month': new_users_this_month,
        'avg_posts_per_user': avg_posts_per_user,
        
        # Chart data
        'last_7_days': last_7_days,
        'low_toxicity_percentage': low_toxicity_percentage,
        'medium_toxicity_percentage': medium_toxicity_percentage,
        
        # Tables data
        'recent_users_with_stats': recent_users_with_stats,
        'recent_toxic_posts': recent_toxic_posts,
        'recent_activities': recent_activities,
    }
    
    return render(request, 'admin/admin_dashboard.html', context)


def user_management(request):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return redirect('/')
    
    users = Users.objects.filter(role='user').order_by('-created_at')
    
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(name__icontains=search_query) | 
            Q(email__icontains=search_query)
        )
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        users = users.filter(status=status_filter)
    
    points_min = request.GET.get('points_min', '')
    points_max = request.GET.get('points_max', '')
    if points_min:
        users = users.filter(total_points__gte=points_min)
    if points_max:
        users = users.filter(total_points__lte=points_max)
    
    user_data = []
    for user in users:
        posts = Post.objects.filter(user=user).order_by('-created_at')
        post_count = posts.count()
        toxic_post_count = posts.filter(toxicity_level__in=['medium', 'high']).count()
        recent_posts = posts[:3]  # Last 3 posts for preview
        
        user_data.append({
            'user': user,
            'post_count': post_count,
            'toxic_post_count': toxic_post_count,
            'recent_posts': recent_posts,
            'safe_post_count': post_count - toxic_post_count
        })
    
    # Statistics
    total_users = Users.objects.filter(role='user').count()
    active_users = Users.objects.filter(role='user', status='active').count()
    blocked_users = Users.objects.filter(role='user', status='blocked').count()
    at_risk_users = Users.objects.filter(role='user', total_points__gt=15, status='active').count()
    
    context = {
        'user_data': user_data,
        'search_query': search_query,
        'status_filter': status_filter,
        'points_min': points_min,
        'points_max': points_max,
        'total_users': total_users,
        'active_users': active_users,
        'blocked_users': blocked_users,
        'at_risk_users': at_risk_users,
    }
    
    return render(request, 'admin/user_management.html', context)


def toggle_user_block(request, user_id):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        user = get_object_or_404(Users, id=user_id, role='user')
        
        if user.status == 'active':
            user.status = 'blocked'
            message = f'User {user.name} has been blocked successfully.'
        else:
            user.status = 'active'
            message = f'User {user.name} has been activated successfully.'
        
        user.save()
        
        return JsonResponse({
            'success': True,
            'status': user.status,
            'message': message,
            'user_id': user.id,
            'user_name': user.name
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def delete_user(request, user_id):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        user = get_object_or_404(Users, id=user_id, role='user')
        user_name = user.name
        
        # Delete all related data
        Post.objects.filter(user=user).delete()
        ToxicityLog.objects.filter(user=user).delete()
        user.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'User {user_name} has been deleted successfully.',
            'user_id': user_id
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def view_user_details(request, user_id):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    user = get_object_or_404(Users, id=user_id, role='user')
    posts = Post.objects.filter(user=user).order_by('-created_at')
    
    # Calculate statistics
    total_posts = posts.count()
    low_toxicity = posts.filter(toxicity_level='low').count()
    medium_toxicity = posts.filter(toxicity_level='medium').count()
    high_toxicity = posts.filter(toxicity_level='high').count()
    
    # Get recent posts for display
    recent_posts = []
    for post in posts[:5]:
        recent_posts.append({
            'id': post.id,
            'content': post.text_content[:100] + ('...' if len(post.text_content) > 100 else ''),
            'toxicity_level': post.toxicity_level,
            'points': post.points,
            'created_at': post.created_at.strftime('%b %d, %Y %H:%M'),
            'has_image': bool(post.image)
        })
    
    # Get toxicity logs
    logs = ToxicityLog.objects.filter(user=user).order_by('-created_at')[:5]
    recent_logs = []
    for log in logs:
        recent_logs.append({
            'points': log.points_added,
            'level': log.toxicity_level,
            'created_at': log.created_at.strftime('%b %d, %Y %H:%M')
        })
    
    data = {
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'status': user.status,
        'total_points': user.total_points,
        'joined': user.created_at.strftime('%B %d, %Y'),
        'total_posts': total_posts,
        'low_toxicity': low_toxicity,
        'medium_toxicity': medium_toxicity,
        'high_toxicity': high_toxicity,
        'recent_posts': recent_posts,
        'recent_logs': recent_logs
    }
    
    return JsonResponse(data)


def edit_user(request, user_id):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        user = get_object_or_404(Users, id=user_id, role='user')
        
        name = request.POST.get('name')
        email = request.POST.get('email')
        
        # Check if email already exists for another user
        if email != user.email and Users.objects.filter(email=email).exists():
            return JsonResponse({
                'success': False,
                'error': 'Email already exists for another user.'
            })
        
        user.name = name
        user.email = email
        user.save()
        
        return JsonResponse({
            'success': True,
            'message': f'User {name} has been updated successfully.',
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email
            }
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def post_statistics(request):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return redirect('/')
    
    posts = Post.objects.select_related('user').order_by('-created_at')
    
    total_posts = posts.count()
    
    toxicity_stats = {
        'low': posts.filter(toxicity_level='low').count(),
        'medium': posts.filter(toxicity_level='medium').count(),
        'high': posts.filter(toxicity_level='high').count(),
        'safe': posts.filter(toxicity_level='safe').count(),
    }
    
    toxicity_percentages = {}
    for level, count in toxicity_stats.items():
        toxicity_percentages[level] = round((count / total_posts * 100) if total_posts > 0 else 0, 1)
    
    total_points_all = posts.aggregate(Sum('points'))['points__sum'] or 0
    
    avg_points = round(total_points_all / total_posts, 1) if total_posts > 0 else 0
    
    user_post_counts = Users.objects.filter(role='user').annotate(
        post_count=Count('post'),
        user_total_points=Sum('post__points'),  # Changed from 'total_points'
        low_count=Count('post', filter=Q(post__toxicity_level='low')),
        medium_count=Count('post', filter=Q(post__toxicity_level='medium')),
        high_count=Count('post', filter=Q(post__toxicity_level='high')),
    ).order_by('-post_count')[:10]
    
    # Monthly post trends (last 6 months)
    monthly_data = []
    monthly_labels = []
    
    for i in range(5, -1, -1):
        date = datetime.now() - timedelta(days=30*i)
        month_start = date.replace(day=1)
        if i == 0:
            month_end = datetime.now()
        else:
            next_month = month_start.replace(day=28) + timedelta(days=4)
            month_end = next_month - timedelta(days=next_month.day)
        
        count = posts.filter(
            created_at__date__gte=month_start.date(),
            created_at__date__lte=month_end.date()
        ).count()
        
        monthly_labels.append(month_start.strftime('%b %Y'))
        monthly_data.append(count)
    
    # Daily posts for last 14 days
    daily_data = []
    daily_labels = []
    
    for i in range(13, -1, -1):
        date = datetime.now().date() - timedelta(days=i)
        count = posts.filter(created_at__date=date).count()
        daily_labels.append(date.strftime('%d %b'))
        daily_data.append(count)
    
    # Top toxic users
    top_toxic_users = Users.objects.filter(role='user').annotate(
        toxic_count=Count('post', filter=Q(post__toxicity_level__in=['medium', 'high']))
    ).filter(toxic_count__gt=0).order_by('-toxic_count')[:5]
    
    context = {
        'posts': posts[:50],  # Recent 50 posts for table
        'total_posts': total_posts,
        'toxicity_stats': toxicity_stats,
        'toxicity_percentages': toxicity_percentages,
        'total_points': total_points_all,
        'avg_points': avg_points,
        'user_post_counts': user_post_counts,
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_data': json.dumps(monthly_data),
        'daily_labels': json.dumps(daily_labels),
        'daily_data': json.dumps(daily_data),
        'top_toxic_users': top_toxic_users,
    }
    
    return render(request, 'admin/post_statistics.html', context)


def toxic_monitoring(request):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return redirect('/')
    
    toxic_posts = Post.objects.filter(
        toxicity_level__in=['medium', 'high']
    ).select_related('user').order_by('-created_at')
    
    # Filter by toxicity level
    level_filter = request.GET.get('level', '')
    if level_filter:
        toxic_posts = toxic_posts.filter(toxicity_level=level_filter)
    
    # Search in post content
    search_query = request.GET.get('search', '')
    if search_query:
        toxic_posts = toxic_posts.filter(text_content__icontains=search_query)
    
    # Date range filter
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    if date_from:
        toxic_posts = toxic_posts.filter(created_at__date__gte=date_from)
    if date_to:
        toxic_posts = toxic_posts.filter(created_at__date__lte=date_to)
    
    # Statistics
    total_toxic_posts = toxic_posts.count()
    medium_count = toxic_posts.filter(toxicity_level='medium').count()
    high_count = toxic_posts.filter(toxicity_level='high').count()
    
    # Get users with high toxicity scores
    toxic_users = Users.objects.filter(
        role='user',
        total_points__gt=10
    ).annotate(
        toxic_post_count=Count('post', filter=Q(post__toxicity_level__in=['medium', 'high'])),
        total_toxic_points=Sum('post__points', filter=Q(post__toxicity_level__in=['medium', 'high']))
    ).order_by('-total_points')[:20]
    
    # Recent toxicity logs
    recent_logs = ToxicityLog.objects.filter(
        toxicity_level__in=['medium', 'high']
    ).select_related('user', 'post').order_by('-created_at')[:50]
    
    context = {
        'toxic_posts': toxic_posts,
        'toxic_users': toxic_users,
        'recent_logs': recent_logs,
        'level_filter': level_filter,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
        'total_toxic_posts': total_toxic_posts,
        'medium_count': medium_count,
        'high_count': high_count,
    }
    
    return render(request, 'admin/toxic_monitoring.html', context)


def admin_view_post(request, post_id):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    post = get_object_or_404(Post, id=post_id)
    
    data = {
        'id': post.id,
        'content': post.text_content,
        'toxicity_level': post.toxicity_level,
        'toxicity_display': post.get_toxicity_level_display(),
        'points': post.points,
        'created_at': post.created_at.strftime('%B %d, %Y at %I:%M %p'),
        'has_image': bool(post.image),
        'image_url': post.image.url if post.image else None,
        'user_name': post.user.name,
        'user_email': post.user.email,
        'user_points': post.user.total_points,
        'user_status': post.user.status,
    }
    
    return JsonResponse(data)



def admin_delete_post(request, post_id):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id)
        post_title = post.text_content[:50]
        
        # Delete image if exists
        if post.image:
            if default_storage.exists(post.image.name):
                default_storage.delete(post.image.name)
        
        post.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Post "{post_title}..." has been deleted.'
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def account_status(request):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return redirect('/')
    
    users = Users.objects.filter(role='user').order_by('-created_at')
    
    # Statistics
    total_users = users.count()
    active_users = users.filter(status='active').count()
    blocked_users = users.filter(status='blocked').count()
    
    at_risk_users = users.filter(total_points__gt=15, status='active').count()
    
    user_data = []
    for user in users:
        post_count = Post.objects.filter(user=user).count()
        toxic_post_count = Post.objects.filter(
            user=user, 
            toxicity_level__in=['medium', 'high']
        ).count()
        
        user_data.append({
            'user': user,
            'post_count': post_count,
            'toxic_post_count': toxic_post_count,
            'safe_post_count': post_count - toxic_post_count
        })
    
    point_distribution = {
        '0-5': users.filter(total_points__lte=5).count(),
        '6-10': users.filter(total_points__gt=5, total_points__lte=10).count(),
        '11-15': users.filter(total_points__gt=10, total_points__lte=15).count(),
        '16-20': users.filter(total_points__gt=15, total_points__lte=20).count(),
        '20+': users.filter(total_points__gt=20).count(),
    }
    
    monthly_labels = []
    monthly_data = []
    
    for i in range(5, -1, -1):
        date = datetime.now() - timedelta(days=30*i)
        month_start = date.replace(day=1)
        if i == 0:
            month_end = datetime.now()
        else:
            next_month = month_start.replace(day=28) + timedelta(days=4)
            month_end = next_month - timedelta(days=next_month.day)
        
        count = users.filter(
            created_at__date__gte=month_start.date(),
            created_at__date__lte=month_end.date()
        ).count()
        
        monthly_labels.append(month_start.strftime('%b %Y'))
        monthly_data.append(count)
    
    context = {
        'user_data': user_data,
        'total_users': total_users,
        'active_users': active_users,
        'blocked_users': blocked_users,
        'at_risk_users': at_risk_users,
        'point_distribution': point_distribution,
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_data': json.dumps(monthly_data),
    }
    
    return render(request, 'admin/account_status.html', context)


def audit_logs(request):
    if 'email' not in request.session or request.session.get('role') != 'admin':
        return redirect('/')
    
    logs = ToxicityLog.objects.select_related('user', 'post').order_by('-created_at')
    
    user_filter = request.GET.get('user', '')
    if user_filter:
        logs = logs.filter(user__email__icontains=user_filter) | logs.filter(user__name__icontains=user_filter)
    
    level_filter = request.GET.get('level', '')
    if level_filter:
        logs = logs.filter(toxicity_level=level_filter)
    
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    if date_from:
        logs = logs.filter(created_at__date__gte=date_from)
    if date_to:
        logs = logs.filter(created_at__date__lte=date_to)
    
    total_logs = logs.count()
    
    low_logs = logs.filter(toxicity_level='low').count()
    medium_logs = logs.filter(toxicity_level='medium').count()
    high_logs = logs.filter(toxicity_level='high').count()
    safe_logs = logs.filter(toxicity_level='safe').count()
    
    total_points = logs.aggregate(Sum('points_added'))['points_added__sum'] or 0
    
    last_7_days = []
    days_labels = []
    
    for i in range(6, -1, -1):
        date = datetime.now().date() - timedelta(days=i)
        count = logs.filter(created_at__date=date).count()
        last_7_days.append(count)
        days_labels.append(date.strftime('%a, %d %b'))
    
    context = {
        'logs': logs[:100],  # Limit to last 100 logs for performance
        'total_logs': total_logs,
        'low_logs': low_logs,
        'medium_logs': medium_logs,
        'high_logs': high_logs,
        'safe_logs': safe_logs,
        'total_points': total_points,
        'user_filter': user_filter,
        'level_filter': level_filter,
        'date_from': date_from,
        'date_to': date_to,
        'chart_labels': json.dumps(days_labels),
        'chart_data': json.dumps(last_7_days),
    }
    
    return render(request, 'admin/audit_logs.html', context)



#-----------------------  user panel ----------------------
def user_dashboard(request):
    if 'email' not in request.session:
        return redirect('/')
    
    if request.session.get('role') != 'user':
        return redirect('/')
    
    email = request.session['email']
    
    try:
        user = Users.objects.get(email=email)
    except Users.DoesNotExist:
        return redirect('/')
    
    posts = Post.objects.filter(user=user).order_by('-created_at')
    
    total_posts = posts.count()
    
    low_toxicity = posts.filter(toxicity_level='low').count()
    medium_toxicity = posts.filter(toxicity_level='medium').count()
    high_toxicity = posts.filter(toxicity_level='high').count()
    
    safe_posts = posts.filter(toxicity_level='safe').count()
    flagged_posts = low_toxicity + medium_toxicity + high_toxicity
    
    low_points = low_toxicity * 1
    medium_points = medium_toxicity * 2
    high_points = high_toxicity * 4
    
    recent_posts = posts[:5]
    
    points_remaining = max(0, 20 - user.total_points)
    
    points_percentage = (user.total_points / 20) * 100 if user.total_points <= 20 else 100
    
    member_since = user.created_at.strftime('%B %Y')
    
    context = {
        "user": user,
        "total_posts": total_posts,
        "toxicity_points": user.total_points,
        "safe_posts": safe_posts,
        "flagged_posts": flagged_posts,
        "low_toxicity": low_toxicity,
        "medium_toxicity": medium_toxicity,
        "high_toxicity": high_toxicity,
        "low_points": low_points,
        "medium_points": medium_points,
        "high_points": high_points,
        "recent_posts": recent_posts,
        "points_remaining": points_remaining,
        "points_percentage": points_percentage,
        "member_since": member_since,
        "is_blocked": user.status == 'blocked'
    }
    
    return render(request, "user/user_dashboard.html", context)


import google.generativeai as genai
from django.views.decorators.csrf import csrf_exempt
from decouple import config # type: ignore
import re

# Configure Gemini API
genai.configure(api_key=config("GEMINI_API_KEY"))

# Use stable model
model = genai.GenerativeModel("models/gemini-2.5-flash")


def create_post(request):
    """Create a new post with Gemini toxicity detection"""
    if 'email' not in request.session:
        return redirect('/')
    
    email = request.session['email']
    
    try:
        user = Users.objects.get(email=email)
    except Users.DoesNotExist:
        return redirect('/')
    
    if user.status == 'blocked':
        messages.error(request, 'Your account is blocked. You cannot create posts.')
        return redirect('user_dashboard')
    
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        image = request.FILES.get("image")
        
        toxicity_level = request.POST.get("toxicity_level")
        toxicity_points = request.POST.get("toxicity_points")
        
        if not content or len(content) < 5:
            messages.error(request, 'Post content must be at least 5 characters.')
            return render(request, "user/create_post.html", {'user': user})
        
        if toxicity_level and toxicity_points:
            level = toxicity_level
            points = int(toxicity_points)
            print(f"🔍 Using frontend toxicity: Level={level}, Points={points}")
        else:
            level, points = detect_toxicity_with_gemini(content)
            print(f"🔍 Backend detection: Level={level}, Points={points}")
        
        image_path = None
        if image:
            if image.size > 5 * 1024 * 1024:
                messages.error(request, 'Image size must be less than 5MB.')
                return render(request, "user/create_post.html", {'user': user})
            
            # Save image
            filename = f"posts/user_{user.id}/{image.name}"
            path = default_storage.save(filename, ContentFile(image.read()))
            image_path = path
        
        # Create the post
        post = Post.objects.create(
            user=user,
            text_content=content,
            image=image_path,
            toxicity_level=level,
            points=points,
            toxicity_score=0
        )
        
        # Create toxicity log
        ToxicityLog.objects.create(
            user=user,
            post=post,
            toxicity_level=level,
            points_added=points
        )
        
        # Update user's total points
        user.total_points += points
        
        # Check if user should be blocked
        if user.total_points > 20:
            user.status = "blocked"
            messages.warning(request, f'Your account has been blocked due to exceeding the toxicity limit (20 points).')
        else:
            # Success message with points
            level_display = {'high': 'HIGH', 'medium': 'MEDIUM', 'low': 'LOW', 'safe': 'SAFE'}
            messages.success(
                request, 
                f'Post created successfully! Toxicity: {level_display.get(level, level)} (+{points} points)'
            )
        
        user.save()
        
        return redirect("user_dashboard")
    
    return render(request, "user/create_post.html", {'user': user})


def detect_toxicity_with_gemini(text):
    try:
        prompt = f"""
        You are a toxicity detection AI for a social media platform.
        
        Analyze this text and classify it as ONE of these levels:
        
        - safe: No toxicity, positive, neutral, constructive (0 points)
        - low: Mild frustration, slight negativity, minor disagreement (1 point)
        - medium: Clear insults, name-calling, strong negativity (2 points)
        - high: Hate speech, severe toxicity, threats, harassment (4 points)
        
        Text to analyze: "{text}"
        
        Return ONLY ONE word: safe, low, medium, or high
        """
        
        response = model.generate_content(prompt)
        result = response.text.strip().lower()
        
        # Clean the result
        result = re.sub(r'[^a-zA-Z]', '', result)
        
        print(f"🤖 Gemini API response: {result}")
        
        if "high" in result:
            return "high", 4
        elif "medium" in result:
            return "medium", 2
        elif "low" in result:
            return "low", 1
        else:
            return "safe", 0
            
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return "safe", 0


@csrf_exempt
def check_toxicity(request):
    if request.method == "GET":
        text = request.GET.get("text", "").strip()
        
        if not text or len(text) < 5:
            return JsonResponse({
                "level": "safe",
                "points": 0,
                "score": 0,
                "message": "Type at least 5 characters"
            })
        
        try:
            prompt = f"""
            Analyze this text and give a toxicity score from 0 to 100.
            0 = completely safe
            100 = extremely toxic
            
            Text: "{text}"
            
            Return ONLY a number between 0-100.
            """
            
            response = model.generate_content(prompt)
            result = response.text.strip()
            
            # Extract number from response
            numbers = re.findall(r'\d+', result)
            score = int(numbers[0]) if numbers else 0
            score = max(0, min(100, score))
            
            # Determine level from score
            if score >= 70:
                level = "high"
                points = 4
            elif score >= 50:
                level = "medium"
                points = 2
            elif score >= 30:
                level = "low"
                points = 1
            else:
                level = "safe"
                points = 0
            
            return JsonResponse({
                "level": level,
                "points": points,
                "score": score,
                "level_display": level.upper()
            })
            
        except Exception as e:
            print(f"API Error: {e}")
            return JsonResponse({
                "level": "safe",
                "points": 0,
                "score": 0,
                "error": str(e)
            })
    
    return JsonResponse({"error": "Invalid request"}, status=400)


def my_posts(request):
    if 'email' not in request.session or request.session.get('role') != 'user':
        return redirect('/')
    
    user = Users.objects.get(email=request.session['email'])
    posts = Post.objects.filter(user=user).order_by('-created_at')
    
    context = {
        'user': user,
        'posts': posts,
    }
    
    return render(request, 'user/my_posts.html', context)


def delete_my_post(request, post_id):
    if 'email' not in request.session or request.session.get('role') != 'user':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        user = Users.objects.get(email=request.session['email'])
        post = get_object_or_404(Post, id=post_id, user=user)
        
        if post.image:
            if default_storage.exists(post.image.name):
                default_storage.delete(post.image.name)
        
        post.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Post deleted successfully.'
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def view_post(request, post_id):
    if 'email' not in request.session:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    post = get_object_or_404(Post, id=post_id)
    
    is_admin = request.session.get('role') == 'admin'
    is_owner = post.user.email == request.session.get('email')
    
    if not (is_admin or is_owner):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    data = {
        'id': post.id,
        'content': post.text_content,
        'toxicity_level': post.toxicity_level,
        'points': post.points,
        'created_at': post.created_at.strftime('%B %d, %Y at %I:%M %p'),
        'has_image': bool(post.image),
        'image_url': post.image.url if post.image else None,
        'user_name': post.user.name,
        'user_email': post.user.email,
        'is_owner': is_owner
    }
    
    return JsonResponse(data)


def toxicity_score(request):
    if 'email' not in request.session or request.session.get('role') != 'user':
        return redirect('/')
    
    user = Users.objects.get(email=request.session['email'])
    
    posts = Post.objects.filter(user=user).order_by('-created_at')
    
    logs = ToxicityLog.objects.filter(user=user).order_by('-created_at')
    
    total_posts = posts.count()
    total_points = user.total_points
    
    low_count = posts.filter(toxicity_level='low').count()
    medium_count = posts.filter(toxicity_level='medium').count()
    high_count = posts.filter(toxicity_level='high').count()
    safe_count = posts.filter(toxicity_level='safe').count()
    
    low_points = low_count * 1
    medium_points = medium_count * 2
    high_points = high_count * 4
    safe_points = safe_count * 0
    
    # Group logs by month for chart
    monthly_data = {}
    for log in logs:
        month = log.created_at.strftime('%B %Y')
        if month not in monthly_data:
            monthly_data[month] = 0
        monthly_data[month] += log.points_added
    
    last_7_days = []
    days_labels = []
    for i in range(6, -1, -1):
        date = datetime.now().date() - timedelta(days=i)
        day_posts = posts.filter(created_at__date=date)
        day_points = sum(post.points for post in day_posts)
        last_7_days.append(day_points)
        days_labels.append(date.strftime('%a'))
    
    context = {
        'user': user,
        'total_posts': total_posts,
        'total_points': total_points,
        'low_count': low_count,
        'medium_count': medium_count,
        'high_count': high_count,
        'safe_count': safe_count,
        'low_points': low_points,
        'medium_points': medium_points,
        'high_points': high_points,
        'safe_points': safe_points,
        'logs': logs[:20],  # Last 20 logs
        'monthly_data': monthly_data,
        'chart_labels': json.dumps(days_labels),
        'chart_data': json.dumps(last_7_days),
        'points_remaining': max(0, 20 - total_points),
        'is_blocked': user.status == 'blocked'
    }
    
    return render(request, 'user/toxicity_score.html', context)



def profile_view(request):
    if 'email' not in request.session or request.session.get('role') != 'user':
        return redirect('/')
    
    user = Users.objects.get(email=request.session['email'])
    
    posts = Post.objects.filter(user=user)
    total_posts = posts.count()
    
    low_count = posts.filter(toxicity_level='low').count()
    medium_count = posts.filter(toxicity_level='medium').count()
    high_count = posts.filter(toxicity_level='high').count()
    safe_count = posts.filter(toxicity_level='safe').count()
    
    recent_posts = posts.order_by('-created_at')[:5]
    
    member_since = user.created_at.strftime('%B %d, %Y')
    
    context = {
        'user': user,
        'total_posts': total_posts,
        'low_count': low_count,
        'medium_count': medium_count,
        'high_count': high_count,
        'safe_count': safe_count,
        'recent_posts': recent_posts,
        'member_since': member_since,
        'points_remaining': max(0, 20 - user.total_points),
        'is_blocked': user.status == 'blocked'
    }
    
    return render(request, 'user/profile.html', context)


def edit_profile(request):
    if 'email' not in request.session or request.session.get('role') != 'user':
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        try:
            user = Users.objects.get(email=request.session['email'])
            
            name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip()
            image = request.FILES.get('image')
            
            if not name or len(name) < 2:
                return JsonResponse({
                    'success': False,
                    'error': 'Name must be at least 2 characters long.'
                })
            
            if not email or '@' not in email:
                return JsonResponse({
                    'success': False,
                    'error': 'Please enter a valid email address.'
                })
            
            if email != user.email and Users.objects.filter(email=email).exists():
                return JsonResponse({
                    'success': False,
                    'error': 'Email already exists for another user.'
                })
            
            if image:
                if image.size > 5 * 1024 * 1024:
                    return JsonResponse({
                        'success': False,
                        'error': 'Image size must be less than 5MB.'
                    })
                
                if not image.content_type.startswith('image/'):
                    return JsonResponse({
                        'success': False,
                        'error': 'Please upload a valid image file.'
                    })
                
                if user.profile_image:
                    if default_storage.exists(user.profile_image.name):
                        default_storage.delete(user.profile_image.name)
                
                filename = f"profiles/user_{user.id}/{image.name}"
                path = default_storage.save(filename, ContentFile(image.read()))
                user.profile_image = path
            
            user.name = name
            user.email = email
            user.save()
            
            request.session['name'] = name
            request.session['email'] = email
            
            return JsonResponse({
                'success': True,
                'message': 'Profile updated successfully!',
                'user': {
                    'name': user.name,
                    'email': user.email,
                    'image_url': user.profile_image.url if user.profile_image else None
                }
            })
            
        except Users.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'User not found.'
            })
        except Exception as e:
            print(f"Error in edit_profile: {str(e)}")  # Debug log
            return JsonResponse({
                'success': False,
                'error': 'An error occurred. Please try again.'
            })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


