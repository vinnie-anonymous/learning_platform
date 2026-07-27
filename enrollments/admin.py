from django.contrib import admin
from .models import Enrollment, LessonCompletion

admin.site.register(Enrollment)
admin.site.register(LessonCompletion)