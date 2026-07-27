from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import inch, mm
from reportlab.lib import colors
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from django.core.files import File
from django.conf import settings
from django.utils import timezone
from .models import Certificate


def generate_certificate_pdf(student_name, course_title, issued_at, verification_code):
    """Return a certificate PDF in memory for the download endpoint."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=landscape(A4))
    width, height = landscape(A4)
    pdf.setStrokeColor(colors.HexColor('#b8860b'))
    pdf.setLineWidth(5)
    pdf.rect(24, 24, width - 48, height - 48)
    pdf.setFont('Helvetica-Bold', 34)
    pdf.setFillColor(colors.HexColor('#1f2937'))
    pdf.drawCentredString(width / 2, height - 105, 'CERTIFICATE OF COMPLETION')
    pdf.setFont('Helvetica', 17)
    pdf.drawCentredString(width / 2, height - 145, 'This certifies that')
    pdf.setFillColor(colors.HexColor('#1d4ed8'))
    pdf.setFont('Helvetica-Bold', 30)
    pdf.drawCentredString(width / 2, height - 195, student_name)
    pdf.setFillColor(colors.black)
    pdf.setFont('Helvetica', 17)
    pdf.drawCentredString(width / 2, height - 235, 'has successfully completed')
    pdf.setFillColor(colors.HexColor('#1d4ed8'))
    pdf.setFont('Helvetica-Bold', 26)
    pdf.drawCentredString(width / 2, height - 280, course_title)
    pdf.setFillColor(colors.black)
    pdf.setFont('Helvetica', 14)
    pdf.drawCentredString(width / 2, height - 320, 'Issued ' + issued_at.strftime('%B %d, %Y'))
    pdf.setFont('Helvetica', 9)
    pdf.setFillColor(colors.grey)
    pdf.drawCentredString(width / 2, 52, 'Verification code: ' + str(verification_code))
    pdf.save()
    buffer.seek(0)
    return buffer
import os

def generate_certificate(user, course, enrollment):
    """Generate PDF certificate for a student who completed a course"""
    try:
        # Create certificate record
        certificate, created = Certificate.objects.get_or_create(enrollment=enrollment)
        
        # Create PDF in memory
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=landscape(A4))
        width, height = landscape(A4)
        
        # Set up fonts
        try:
            # Try to use a fancy font if available
            pdfmetrics.registerFont(TTFont('Helvetica', 'Helvetica'))
        except:
            pass
        
        # Draw border
        c.setStrokeColor(colors.gold)
        c.setLineWidth(5)
        c.rect(20, 20, width-40, height-40)
        
        # Inner border
        c.setStrokeColor(colors.goldenrod)
        c.setLineWidth(2)
        c.rect(30, 30, width-60, height-60)
        
        # Draw decorative corners
        corner_size = 30
        c.setFillColor(colors.gold)
        c.setStrokeColor(colors.gold)
        
        # Top left corner
        c.rect(25, height-25, corner_size, corner_size, fill=1)
        # Top right corner
        c.rect(width-25-corner_size, height-25, corner_size, corner_size, fill=1)
        # Bottom left corner
        c.rect(25, 25-corner_size, corner_size, corner_size, fill=1)
        # Bottom right corner
        c.rect(width-25-corner_size, 25-corner_size, corner_size, corner_size, fill=1)
        
        # Title
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 36)
        c.drawCentredString(width/2, height-80, "CERTIFICATE OF COMPLETION")
        
        # Subtitle
        c.setFont("Helvetica", 18)
        c.drawCentredString(width/2, height-110, "This is to certify that")
        
        # Student name
        c.setFillColor(colors.darkblue)
        c.setFont("Helvetica-Bold", 32)
        student_name = f"{user.first_name} {user.last_name}".strip() or user.username
        c.drawCentredString(width/2, height-160, student_name)
        
        # Course completion text
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 18)
        c.drawCentredString(width/2, height-200, "has successfully completed the course")
        
        # Course name
        c.setFillColor(colors.darkblue)
        c.setFont("Helvetica-Bold", 28)
        c.drawCentredString(width/2, height-250, course.title)
        
        # Date
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 16)
        date_str = timezone.now().strftime("%B %d, %Y")
        c.drawCentredString(width/2, height-290, f"Issued on: {date_str}")
        
        # Certificate ID
        c.setFont("Helvetica", 10)
        c.setFillColor(colors.grey)
        c.drawRightString(width-40, 40, f"Certificate ID: {certificate.certificate_id}")
        
        # Footer line
        c.setStrokeColor(colors.black)
        c.setLineWidth(1)
        c.line(width/2-100, 60, width/2+100, 60)
        
        # Save the PDF
        c.save()
        buffer.seek(0)
        
        # Save PDF to FileField
        filename = f"certificate_{certificate.certificate_id}.pdf"
        certificate.pdf_file.save(filename, File(buffer), save=True)
        
        buffer.close()
        
        # Update certificate URL
        certificate.certificate_url = certificate.pdf_file.url if certificate.pdf_file else None
        certificate.save()
        
        return certificate
        
    except Exception as e:
        print(f"Error generating certificate: {str(e)}")
        return None
