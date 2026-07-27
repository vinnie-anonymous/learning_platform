import uuid
from django.conf import settings
from django.db import models
from courses.models import Course


class Certificate(models.Model):
    """
    One certificate per (student, course). We store a verification code so
    anyone with the link/code can verify authenticity without exposing your
    DB ids. The actual PDF is generated on-the-fly (see certificates/utils.py)
    rather than stored, so re-styling the certificate doesn't require
    regenerating old files -- but you could add a FileField here if you'd
    rather cache the PDF on disk/S3.
    """

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="certificates")
    issued_at = models.DateTimeField(auto_now_add=True)
    verification_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    class Meta:
        unique_together = ("student", "course")

    def __str__(self):
        return f"Certificate: {self.student} - {self.course}"