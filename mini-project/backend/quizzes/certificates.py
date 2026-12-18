import math
import uuid
import pymupdf
from django.conf import settings
from django.utils import timezone
from quizzes.models import Certificate, QuizAttempt


def get_pass_percentage() -> float:
    return float(getattr(settings, 'CERTIFICATE_PASS_PERCENTAGE', 50.0))


def determine_certificate_grade(percentage: float) -> str | None:
    """Return the certificate title/tier based on percentage, or None if below pass threshold."""
    pass_mark = get_pass_percentage()
    if percentage < pass_mark:
        return None
    if percentage >= 90.0:
        return 'Certificate of Excellence (Distinction)'
    if percentage >= 75.0:
        return 'Certificate of Merit (High Distinction)'
    return 'Certificate of Completion (Passed)'


def issue_certificate_for_attempt(attempt: QuizAttempt) -> Certificate | None:
    """
    Create or retrieve a Certificate for a completed QuizAttempt if its percentage meets
    the pass threshold. Returns None if in progress or below passing percentage.
    """
    if attempt.status == QuizAttempt.STATUS_IN_PROGRESS:
        return None

    grade_label = determine_certificate_grade(attempt.accuracy)
    if not grade_label:
        return None

    existing = Certificate.objects.filter(attempt=attempt).first()
    if existing:
        current_name = attempt.owner.full_name
        if existing.recipient_name != current_name:
            existing.recipient_name = current_name
            existing.save(update_fields=['recipient_name'])
        return existing

    code = f'LAI-{timezone.now().year}-{uuid.uuid4().hex[:8].upper()}'
    return Certificate.objects.create(
        owner=attempt.owner,
        attempt=attempt,
        certificate_code=code,
        recipient_name=attempt.owner.full_name,
        quiz_title=attempt.quiz.title,
        material_title=attempt.quiz.source_title,
        score=attempt.score,
        total_marks=attempt.total_marks,
        percentage=attempt.accuracy,
        grade_label=grade_label,
    )


def _format_title_case(name: str) -> str:
    return ' '.join(part[:1].upper() + part[1:].lower() for part in (name or '').strip().split())


def _draw_guilloche_watermark(page, cx: float, cy: float, gold_color: tuple[float, float, float]) -> None:
    """Render a subtle centered geometric guilloche rosette watermark."""
    shape = page.new_shape()
    rx, ry = 175.0, 58.0
    steps = 48
    for i in range(18):
        theta = math.radians(i * 10)
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        pts = []
        for s in range(steps + 1):
            a = 2 * math.pi * s / steps
            lx, ly = rx * math.cos(a), ry * math.sin(a)
            px = cx + lx * cos_t - ly * sin_t
            py = cy + lx * sin_t + ly * cos_t
            pts.append(pymupdf.Point(px, py))
        shape.draw_polyline(pts)
    shape.finish(color=gold_color, width=0.7, stroke_opacity=0.09)

    ring_shape = page.new_shape()
    for radius in (72, 118, 158):
        ring_shape.draw_circle(pymupdf.Point(cx, cy), radius)
    ring_shape.finish(color=gold_color, width=0.7, stroke_opacity=0.08)
    shape.commit()
    ring_shape.commit()


def _draw_corner_ornament(page, x: float, y: float, sx: int, sy: int, navy: tuple, gold: tuple, over_dark: bool = False) -> None:
    """Draw sleek ornamental corner bracket inside the certificate frame."""
    accent_navy = (0.902, 0.773, 0.486) if over_dark else navy
    shape = page.new_shape()
    shape.draw_polyline([
        pymupdf.Point(x + sx * 3, y + sy * 28),
        pymupdf.Point(x + sx * 3, y + sy * 3),
        pymupdf.Point(x + sx * 28, y + sy * 3),
    ])
    shape.finish(color=accent_navy, width=1.6)
    shape.commit()

    filigree = page.new_shape()
    filigree.draw_polyline([
        pymupdf.Point(x + sx * 8, y + sy * 20),
        pymupdf.Point(x + sx * 8, y + sy * 8),
        pymupdf.Point(x + sx * 20, y + sy * 8),
    ])
    filigree.draw_circle(pymupdf.Point(x + sx * 12.5, y + sy * 12.5), 2.2)
    filigree.finish(color=gold, fill=gold, fill_opacity=0.6, width=1.1)
    filigree.commit()


def _draw_gold_seal(page, cx: float, cy: float) -> None:
    """Render a vector scalloped metallic gold rosette seal with notched ribbons."""
    gold_light = (0.93, 0.81, 0.51)
    gold_mid = (0.76, 0.58, 0.25)
    gold_dark = (0.52, 0.36, 0.10)
    seal_ink = (0.33, 0.22, 0.04)

    # Notched hanging ribbons behind seal
    ribbons = page.new_shape()
    left_ribbon = [
        pymupdf.Point(cx - 24, cy + 16),
        pymupdf.Point(cx - 5, cy + 16),
        pymupdf.Point(cx - 13, cy + 68),
        pymupdf.Point(cx - 23, cy + 59),
        pymupdf.Point(cx - 35, cy + 65),
    ]
    right_ribbon = [
        pymupdf.Point(cx + 5, cy + 16),
        pymupdf.Point(cx + 24, cy + 16),
        pymupdf.Point(cx + 35, cy + 65),
        pymupdf.Point(cx + 23, cy + 59),
        pymupdf.Point(cx + 13, cy + 68),
    ]
    ribbons.draw_polyline(left_ribbon)
    ribbons.finish(color=gold_dark, fill=gold_mid, width=1.0, closePath=True)
    ribbons.draw_polyline(right_ribbon)
    ribbons.finish(color=gold_dark, fill=gold_mid, width=1.0, closePath=True)
    ribbons.commit()

    # 28-point scalloped rosette outer disc
    rosette = page.new_shape()
    teeth = 28
    pts = []
    for i in range(teeth * 2):
        r = 40.0 if i % 2 == 0 else 35.0
        a = math.pi * i / teeth
        pts.append(pymupdf.Point(cx + r * math.cos(a), cy + r * math.sin(a)))
    rosette.draw_polyline(pts)
    rosette.finish(color=gold_dark, fill=gold_mid, width=1.2, closePath=True)
    rosette.commit()

    # Concentric embossed inner discs
    inner = page.new_shape()
    inner.draw_circle(pymupdf.Point(cx, cy), 30)
    inner.finish(color=gold_light, fill=gold_light, width=1.1)
    inner.draw_circle(pymupdf.Point(cx, cy), 25.5)
    inner.finish(color=gold_dark, width=0.9, dashes='[2 2] 0')
    inner.draw_circle(pymupdf.Point(cx, cy), 20.5)
    inner.finish(color=gold_dark, width=0.8)
    inner.commit()

    page.insert_textbox(
        pymupdf.Rect(cx - 28, cy - 8, cx + 28, cy + 8),
        'LEARNAI',
        fontsize=8.5,
        fontname='tibo',
        color=seal_ink,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )
    page.insert_textbox(
        pymupdf.Rect(cx - 26, cy + 5, cx + 26, cy + 17),
        'VERIFIED',
        fontsize=5.2,
        fontname='hebo',
        color=gold_dark,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )


def render_certificate_pdf(certificate: Certificate) -> bytes:
    """Generate a premium landscape A4 PDF certificate using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)  # Landscape A4

    ivory = (0.992, 0.984, 0.969)         # #FDFBF7
    navy = (0.059, 0.090, 0.165)          # #0F172A
    gold = (0.706, 0.541, 0.243)          # #B48A3E
    banner_gold = (0.902, 0.773, 0.486)   # #E6C57C
    ribbon_bg = (0.973, 0.980, 0.988)     # #F8FAFC
    muted_text = (0.34, 0.40, 0.48)

    # Ivory canvas & double Royal Navy / Metallic Gold frame
    page.draw_rect(pymupdf.Rect(0, 0, 842, 595), color=ivory, fill=ivory)
    page.draw_rect(pymupdf.Rect(24, 24, 818, 571), color=navy, width=3.5, fill=ivory)
    page.draw_rect(pymupdf.Rect(33, 33, 809, 562), color=gold, width=1.6)

    # Subtle centered guilloche rosette watermark
    _draw_guilloche_watermark(page, 421, 305, gold)

    # Deep Navy Top Header Banner
    page.draw_rect(pymupdf.Rect(33, 33, 809, 82), color=navy, fill=navy)
    page.draw_line(pymupdf.Point(33, 82), pymupdf.Point(809, 82), color=gold, width=1.2)
    page.insert_textbox(
        pymupdf.Rect(65, 48, 777, 74),
        'L E A R N A I   ·   P E R S O N A L I Z E D   L E A R N I N G   &   A S S E S S M E N T   P L A T F O R M',
        fontsize=10,
        fontname='hebo',
        color=banner_gold,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    # Ornamental corners (drawn after banner so all four corners stay crisp)
    _draw_corner_ornament(page, 33, 33, 1, 1, navy, banner_gold, over_dark=True)
    _draw_corner_ornament(page, 809, 33, -1, 1, navy, banner_gold, over_dark=True)
    _draw_corner_ornament(page, 33, 562, 1, -1, navy, gold)
    _draw_corner_ornament(page, 809, 562, -1, -1, navy, gold)

    # Eyebrow & Serif Heading
    page.insert_textbox(
        pymupdf.Rect(60, 100, 782, 122),
        'OFFICIAL ACHIEVEMENT CREDENTIAL',
        fontsize=10,
        fontname='hebo',
        color=gold,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    heading = certificate.grade_label.split('(')[0].strip() or 'Certificate of Merit'
    page.insert_textbox(
        pymupdf.Rect(60, 120, 782, 184),
        heading,
        fontsize=34,
        fontname='tibo',
        color=navy,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    page.insert_textbox(
        pymupdf.Rect(60, 178, 782, 206),
        'This certificate is proudly presented to',
        fontsize=13.5,
        fontname='tiit',
        color=muted_text,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    # Title-cased serif student name + gold underline
    recipient = _format_title_case(certificate.recipient_name)
    page.insert_textbox(
        pymupdf.Rect(60, 204, 782, 268),
        recipient,
        fontsize=32,
        fontname='tibo',
        color=navy,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )
    page.draw_line(pymupdf.Point(230, 258), pymupdf.Point(612, 258), color=gold, width=1.5)

    # Achievement statement
    material_suffix = f' based on {certificate.material_title}' if certificate.material_title else ''
    completion_text = f'for successfully completing {certificate.quiz_title}{material_suffix}'
    page.insert_textbox(
        pymupdf.Rect(95, 274, 747, 326),
        completion_text,
        fontsize=13.5,
        fontname='tiro',
        color=navy,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    # Score Summary Ribbon (#F8FAFC fill, #B48A3E border)
    ribbon_rect = pymupdf.Rect(108, 344, 734, 386)
    page.draw_rect(ribbon_rect, color=gold, width=1.3, fill=ribbon_bg)
    pct_str = f'{certificate.percentage:.0f}%' if float(certificate.percentage).is_integer() else f'{certificate.percentage:.1f}%'
    page.insert_textbox(
        pymupdf.Rect(118, 357, 724, 378),
        f'Score: {certificate.score} / {certificate.total_marks}    |    Percentage: {pct_str}    |    Standing: {certificate.grade_label}',
        fontsize=12,
        fontname='hebo',
        color=navy,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    # Official Gold Seal centered at bottom
    _draw_gold_seal(page, 421, 472)

    # Bottom-left Issued Date & Bottom-right Certificate ID
    issued_str = (
        certificate.issued_at.strftime('%m/%d/%Y').lstrip('0').replace('/0', '/')
        if certificate.issued_at
        else timezone.now().strftime('%m/%d/%Y').lstrip('0').replace('/0', '/')
    )
    page.insert_textbox(
        pymupdf.Rect(62, 514, 290, 538),
        f'Issued on {issued_str}',
        fontsize=11,
        fontname='tiro',
        color=navy,
        align=pymupdf.TEXT_ALIGN_LEFT,
    )
    page.insert_textbox(
        pymupdf.Rect(520, 514, 780, 538),
        f'Certificate ID: {certificate.certificate_code}',
        fontsize=11,
        fontname='tiro',
        color=navy,
        align=pymupdf.TEXT_ALIGN_RIGHT,
    )

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
