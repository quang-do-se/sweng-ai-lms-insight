from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader

output = 'output/pdf/lms-insight-checkpoint-2.pdf'
doc = SimpleDocTemplate(output, pagesize=(612,792), rightMargin=45,leftMargin=45,topMargin=39,bottomMargin=35,title='Checkpoint 2: LMS Insight',author='')
body=ParagraphStyle('body',fontName='Helvetica',fontSize=10.5,leading=14.3,textColor=HexColor('#243440'),spaceAfter=9)
title=ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=21,leading=25,textColor=HexColor('#163247'),spaceAfter=5)
subtitle=ParagraphStyle('subtitle',fontName='Helvetica',fontSize=11,leading=15,textColor=HexColor('#537184'),spaceAfter=16)
paragraphs = [
'Academic Tech administrators currently troubleshoot Canvas LMS issues by manually comparing information across multiple systems, often needing developers to complete the investigation. My POC, <b>LMS Insight</b>, explores how an agent can gather that evidence and help administrators investigate independently. The intended outcome is faster diagnosis, fewer routine developer escalations, and better evidence when escalation is necessary.',
'Since the first checkpoint, I have narrowed the broader troubleshooting concept to a specific use case: <b>Why is a student active in a Canvas section when the enrollment source of truth indicates that they have dropped?</b> The current implementation is a local Python demo with a Gradio interface and a separate FastAPI service that simulates Canvas, AT enrollment logs, and ODIN. It makes actual HTTP requests, but all records are synthetic; production systems are not connected.',
'An administrator enters a student ID and section ID and selects a demo administrator identity. The agent retrieves the Canvas enrollment, relevant AT enrollment history, and expected enrollment status from ODIN. It then builds a chronological evidence timeline, identifies whether the records agree, and presents possible explanations with recommended follow-up checks. The interface also exposes raw responses and a tool-call trace so administrators can inspect the evidence behind the findings.',
'The core investigation uses deterministic rules. An LLM turns the structured findings into a plain-language explanation; it does not choose tools or change enrollments. The demo includes scenarios for unexpected re-enrollment, healthy enrollment, a logged drop with Canvas still active, queued enrollment, unavailable ODIN data, and restricted access.',
'The main challenge is <b>interpreting evidence without overstating what it proves</b>. A successful AT log entry does not necessarily confirm that Canvas changed, and a Canvas modification timestamp does not identify the responsible process. The POC therefore separates observed facts from hypotheses and marks conclusions incomplete when a required source is unavailable.',
'Moving toward a production pilot also requires resolving student and section ID mappings, enrollment-status rules, acceptable synchronization delays, and log coverage across enrollment processes. The demo\'s simulated permissions must be replaced with institutional authentication, authorization, and appropriate student-data controls. EDB integration, MCP tooling, broader troubleshooting, and administrative actions remain future work. The next step is to validate the read-only approach against sanitized historical incidents and evaluate diagnostic accuracy and administrator time savings.'
]
story=[Paragraph('Checkpoint 2: LMS Insight',title),Paragraph('Academic Tech Agent (ATA) | Proof of Concept',subtitle)]
for i,p in enumerate(paragraphs):
 story.append(Paragraph(p,body))
 if i == 2:
  w,h=ImageReader('tmp/pdfs/diagram.png').getSize()
  story.extend([Spacer(1,3),Image('tmp/pdfs/diagram.png',width=522,height=522*h/w),Spacer(1,12)])
doc.build(story)
r=PdfReader(output)
print(f'Pages: {len(r.pages)}')
print(f'Words: {len(r.pages[0].extract_text().split())}')
