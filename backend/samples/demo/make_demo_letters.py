"""Generate demo scam offer letters (PDF with text, scanned PDF, PNG) for testing ScamShield."""
import sys
from pathlib import Path
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

out = Path(sys.argv[1])
HEAD = ["Infosys Limited", "Talent Acquisition & Onboarding Division", "Electronics City, Hosur Road, Bengaluru 560100"]
BODY = """Ref: INF/TA/2026/INT-48213                                   Date: 10 December 2026

Dear Candidate,

Subject: Offer of Internship - Associate Software Trainee (Work From Home)

Congratulations! Based on your resume shortlisted from Naukri, you have been selected for the post of Associate Software Trainee at Infosys Limited. Direct selection - no interview is required.

Stipend: Rs. 38,000 per month. Joining bonus of Rs. 15,000 after 30 days.
Location: Work From Home. Working hours: 3 hours per day.

To confirm your seat, you must complete the following within 24 hours:
1. Pay a refundable onboarding and laptop kit fee of Rs. 3,500 via UPI to infosys.onboard@axl
2. Fill the joining form at https://infosys-onboarding-portal.in/join
3. Send scanned copies of your Aadhaar card, PAN card and bank account details to infosys.hrdesk.recruit@gmail.com

Limited seats are available. Offers not confirmed today will be cancelled and given to waitlisted candidates.
For any queries contact HR Manager Ms. Kavya Reddy on WhatsApp: +91 98450 12xx7

We look forward to welcoming you to the Infosys family.

Regards,
Kavya Reddy
HR Manager - Talent Acquisition
Infosys Limited"""
FOOT = "DEMO SAMPLE FOR SCAMSHIELD TESTING - NOT A REAL OFFER"

# 1) PDF with a text layer
pdf = FPDF(); pdf.add_page(); pdf.set_auto_page_break(True, 15)
pdf.set_fill_color(0, 112, 192); pdf.rect(0, 0, 210, 6, "F")
pdf.set_font("Helvetica", "B", 18); pdf.set_xy(15, 14); pdf.cell(0, 9, HEAD[0], new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 10)
for h in HEAD[1:]:
    pdf.set_x(15); pdf.cell(0, 5, h, new_x="LMARGIN", new_y="NEXT")
pdf.ln(6); pdf.set_font("Helvetica", "", 10.5)
for para in BODY.split("\n"):
    pdf.set_x(15); pdf.multi_cell(180, 5.6, para if para else " ")
pdf.set_y(-14); pdf.set_font("Helvetica", "I", 7.5); pdf.set_text_color(150, 150, 150); pdf.cell(0, 5, FOOT, align="C")
pdf.output(str(out / "fake_infosys_offer_letter.pdf"))

# 2) PNG "photo" of the letter (for screenshot / image upload tests)
W, H = 1240, 1754
img = Image.new("RGB", (W, H), (252, 252, 250)); d = ImageDraw.Draw(img)
def font(size, bold=False):
    return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
d.rectangle([0, 0, W, 34], fill=(0, 112, 192))
y = 80; d.text((90, y), HEAD[0], font=font(56, True), fill=(20, 20, 20)); y += 80
for h in HEAD[1:]:
    d.text((90, y), h, font=font(28), fill=(60, 60, 60)); y += 38
y += 30; f = font(27)
import textwrap
for para in BODY.split("\n"):
    for line in (textwrap.wrap(para, 78) or [""]):
        d.text((90, y), line, font=f, fill=(25, 25, 25)); y += 38
d.text((W // 2, H - 50), FOOT, font=font(20), fill=(160, 160, 160), anchor="mm")
img = img.rotate(0.6, expand=False, fillcolor=(252, 252, 250))  # slightly skewed, like a phone scan
img.save(out / "fake_infosys_offer_letter.png")

# 3) Scanned PDF: image only, no text layer (tests the OCR fallback)
scan = FPDF(); scan.add_page(); scan.image(str(out / "fake_infosys_offer_letter.png"), x=0, y=0, w=210, h=297)
scan.output(str(out / "fake_infosys_offer_letter_scanned.pdf"))
print("ok")
