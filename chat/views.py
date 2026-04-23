from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from .models import Room, Message, UploadedFile
from .forms import FileUploadForm
import os

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from .models import Room, Message, UploadedFile
from .forms import FileUploadForm
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q
import os

def cleanup_expired_files():
    """Delete files older than 24 hours."""
    expiration_time = timezone.now() - timedelta(hours=24)
    expired_files = UploadedFile.objects.filter(uploaded_at__lt=expiration_time)
    for f in expired_files:
        if f.file:
            if os.path.isfile(f.file.path):
                os.remove(f.file.path)
        f.delete()

def index(request):
    cleanup_expired_files()
    
    query = request.GET.get('q')
    if query:
        files = UploadedFile.objects.filter(
            Q(original_name__icontains=query)
        ).order_by('-uploaded_at')
    else:
        files = UploadedFile.objects.all().order_by('-uploaded_at')
    
    if request.method == 'POST' and 'upload_file' in request.POST:
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.save(commit=False)
            uploaded_file.original_name = request.FILES['file'].name
            if form.cleaned_data.get('password'):
                uploaded_file.set_password(form.cleaned_data['password'])
            uploaded_file.save()
            return redirect('index')
    else:
        form = FileUploadForm()

    return render(request, 'chat/index.html', {
        'files': files,
        'form': form,
        'query': query
    })

def room(request, room_name):
    room_obj, created = Room.objects.get_or_create(name=room_name)
    messages = room_obj.messages.all()

    return render(request, 'chat/room.html', {
        'room_name': room_name,
        'messages': messages
    })

def download_file(request, file_id):
    cleanup_expired_files()
    uploaded_file = get_object_or_404(UploadedFile, id=file_id)
    
    # Check if file has expired manually just in case
    if timezone.now() - uploaded_file.uploaded_at > timedelta(hours=24):
        if uploaded_file.file and os.path.isfile(uploaded_file.file.path):
            os.remove(uploaded_file.file.path)
        uploaded_file.delete()
        raise Http404("File has expired.")

    if uploaded_file.password:
        if request.method == 'POST':
            password = request.POST.get('password')
            if uploaded_file.check_file_password(password):
                response = HttpResponse(uploaded_file.file, content_type='application/octet-stream')
                response['Content-Disposition'] = f'attachment; filename="{uploaded_file.original_name}"'
                return response
            else:
                return render(request, 'chat/password_check.html', {'file': uploaded_file, 'error': 'Invalid Password'})
        return render(request, 'chat/password_check.html', {'file': uploaded_file})
    
    response = HttpResponse(uploaded_file.file, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{uploaded_file.original_name}"'
    return response


