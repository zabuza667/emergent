from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage
import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, PieChart, LineChart, Reference
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import json
import asyncio
import traceback

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create storage directory
STORAGE_DIR = ROOT_DIR / 'storage'
STORAGE_DIR.mkdir(exist_ok=True)

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Models
class EmailConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    imap_server: str
    imap_port: int = 993
    smtp_server: str
    smtp_port: int = 465
    email: str
    password: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EmailConfigCreate(BaseModel):
    imap_server: str
    imap_port: int = 993
    smtp_server: str
    smtp_port: int = 465
    email: str
    password: str

class Email(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    from_email: str
    to_email: str
    subject: str
    body: str
    summary: Optional[str] = None
    draft_response: Optional[str] = None
    status: str = "unread"  # unread, read, archived, responded
    priority: str = "medium"  # low, medium, high
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Task(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    task_type: str  # email, calendar, excel, research, expense, document
    status: str = "todo"  # todo, in_validation, done
    priority: str = "medium"
    assigned_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    due_date: Optional[datetime] = None

class TaskCreate(BaseModel):
    title: str
    description: str
    task_type: str
    priority: str = "medium"
    due_date: Optional[str] = None

class CalendarEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    start_time: datetime
    end_time: datetime
    reminder: Optional[int] = 30  # minutes before
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CalendarEventCreate(BaseModel):
    title: str
    description: str
    start_time: str
    end_time: str
    reminder: Optional[int] = 30

class ExcelFile(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    file_path: str
    preview_data: Optional[Dict[str, Any]] = None
    file_type: str = "excel"  # excel, chart
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ExcelRequest(BaseModel):
    request_text: str
    data: Optional[List[Dict[str, Any]]] = None

class ActivityLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    action: str
    details: str
    status: str = "pending"  # pending, completed, failed
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EmailResponse(BaseModel):
    email_id: str
    response_text: str

class EmailAction(BaseModel):
    email_id: str
    action: str  # archive, mark_read

# LLM Service
class LLMService:
    def __init__(self):
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
    
    async def analyze_email(self, subject: str, body: str) -> Dict[str, str]:
        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"email-{uuid.uuid4()}",
                system_message="You are an AI email analyst. Provide concise summaries and professional draft responses."
            ).with_model("openai", "gpt-4o")
            
            prompt = f"""Analyze this email and provide:
1. A brief summary (2-3 bullet points of key information)
2. Priority level (low/medium/high)
3. A professional draft response

Email Subject: {subject}
Email Body: {body}

Respond in JSON format with keys: summary, priority, draft_response"""
            
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            
            # Parse response
            try:
                result = json.loads(response)
            except:
                # Fallback parsing
                result = {
                    "summary": f"Email regarding: {subject}",
                    "priority": "medium",
                    "draft_response": f"Thank you for your email. I will review and respond shortly."
                }
            
            return result
        except Exception as e:
            logging.error(f"LLM analysis error: {str(e)}")
            return {
                "summary": f"Email regarding: {subject}",
                "priority": "medium",
                "draft_response": "Thank you for your email."
            }
    
    async def process_excel_request(self, request_text: str) -> Dict[str, Any]:
        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"excel-{uuid.uuid4()}",
                system_message="You are an AI assistant that helps with Excel and data analysis tasks."
            ).with_model("openai", "gpt-4o")
            
            prompt = f"""Analyze this request and determine:
1. What type of Excel file or chart is needed (table, bar_chart, pie_chart, line_chart)
2. Suggested structure or data format
3. Any additional recommendations

Request: {request_text}

Respond in JSON format with keys: file_type, structure, recommendations"""
            
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            
            try:
                result = json.loads(response)
            except:
                result = {
                    "file_type": "table",
                    "structure": "Basic data table",
                    "recommendations": "Create a simple table with the provided data"
                }
            
            return result
        except Exception as e:
            logging.error(f"Excel request processing error: {str(e)}")
            return {
                "file_type": "table",
                "structure": "Basic table",
                "recommendations": "Create a basic table"
            }

llm_service = LLMService()

# Email Service
class EmailService:
    @staticmethod
    async def fetch_emails(config: EmailConfig, max_emails: int = 10) -> List[Dict]:
        try:
            mail = imaplib.IMAP4_SSL(config.imap_server, config.imap_port)
            mail.login(config.email, config.password)
            mail.select('inbox')
            
            status, messages = mail.search(None, 'ALL')
            email_ids = messages[0].split()
            
            emails = []
            for email_id in email_ids[-max_emails:]:
                status, msg_data = mail.fetch(email_id, '(RFC822)')
                
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        
                        subject = decode_header(msg['Subject'])[0][0]
                        if isinstance(subject, bytes):
                            subject = subject.decode()
                        
                        from_email = msg['From']
                        
                        if msg.is_multipart():
                            body = ""
                            for part in msg.walk():
                                if part.get_content_type() == "text/plain":
                                    body = part.get_payload(decode=True).decode()
                                    break
                        else:
                            body = msg.get_payload(decode=True).decode()
                        
                        emails.append({
                            'from_email': from_email,
                            'to_email': config.email,
                            'subject': subject,
                            'body': body[:500]  # Limit body length
                        })
            
            mail.close()
            mail.logout()
            return emails
        except Exception as e:
            logging.error(f"Email fetch error: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Failed to fetch emails: {str(e)}")
    
    @staticmethod
    async def send_email(config: EmailConfig, to_email: str, subject: str, body: str):
        try:
            msg = MIMEMultipart()
            msg['From'] = config.email
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP_SSL(config.smtp_server, config.smtp_port)
            server.login(config.email, config.password)
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            logging.error(f"Email send error: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Failed to send email: {str(e)}")

email_service = EmailService()

# Excel Service
class ExcelServiceClass:
    @staticmethod
    async def create_table(name: str, data: List[Dict[str, Any]]) -> str:
        try:
            df = pd.DataFrame(data)
            file_path = STORAGE_DIR / f"{name}_{uuid.uuid4()}.xlsx"
            
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Data"
            
            # Headers
            for col_idx, col_name in enumerate(df.columns, 1):
                cell = ws.cell(row=1, column=col_idx, value=col_name)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                cell.alignment = Alignment(horizontal="center")
            
            # Data
            for row_idx, row_data in enumerate(df.values, 2):
                for col_idx, value in enumerate(row_data, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)
            
            wb.save(file_path)
            return str(file_path)
        except Exception as e:
            logging.error(f"Table creation error: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Failed to create table: {str(e)}")
    
    @staticmethod
    async def create_chart(name: str, data: List[Dict[str, Any]], chart_type: str = "bar") -> str:
        try:
            df = pd.DataFrame(data)
            file_path = STORAGE_DIR / f"{name}_{uuid.uuid4()}.png"
            
            plt.figure(figsize=(10, 6))
            
            if chart_type == "bar" and len(df.columns) >= 2:
                plt.bar(df.iloc[:, 0], df.iloc[:, 1])
                plt.xlabel(df.columns[0])
                plt.ylabel(df.columns[1])
            elif chart_type == "pie" and len(df.columns) >= 2:
                plt.pie(df.iloc[:, 1], labels=df.iloc[:, 0], autopct='%1.1f%%')
            elif chart_type == "line" and len(df.columns) >= 2:
                plt.plot(df.iloc[:, 0], df.iloc[:, 1], marker='o')
                plt.xlabel(df.columns[0])
                plt.ylabel(df.columns[1])
            else:
                plt.bar(range(len(df)), df.iloc[:, 0])
            
            plt.title(name)
            plt.tight_layout()
            plt.savefig(file_path, dpi=100)
            plt.close()
            
            return str(file_path)
        except Exception as e:
            logging.error(f"Chart creation error: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Failed to create chart: {str(e)}")

excel_service_instance = ExcelServiceClass()

# Routes
@api_router.get("/")
async def root():
    return {"message": "AI Administrative Assistant API"}

# Email Configuration
@api_router.post("/email-config", response_model=EmailConfig)
async def save_email_config(config: EmailConfigCreate):
    config_dict = config.model_dump()
    config_obj = EmailConfig(**config_dict)
    
    doc = config_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    # Delete old config and insert new
    await db.email_configs.delete_many({})
    await db.email_configs.insert_one(doc)
    
    # Log activity
    await log_activity("Email config saved", "Email configuration updated successfully")
    
    return config_obj

@api_router.get("/email-config")
async def get_email_config():
    config = await db.email_configs.find_one({}, {"_id": 0})
    if not config:
        return None
    
    if isinstance(config.get('timestamp'), str):
        config['timestamp'] = datetime.fromisoformat(config['timestamp'])
    
    return config

# Email Management
@api_router.post("/emails/fetch")
async def fetch_emails():
    config_dict = await db.email_configs.find_one({}, {"_id": 0})
    if not config_dict:
        raise HTTPException(status_code=404, detail="Email configuration not found")
    
    if isinstance(config_dict.get('timestamp'), str):
        config_dict['timestamp'] = datetime.fromisoformat(config_dict['timestamp'])
    
    config = EmailConfig(**config_dict)
    
    # Fetch emails
    emails = await email_service.fetch_emails(config, max_emails=5)
    
    # Analyze each email with LLM
    processed_emails = []
    for email_data in emails:
        analysis = await llm_service.analyze_email(email_data['subject'], email_data['body'])
        
        email_obj = Email(
            from_email=email_data['from_email'],
            to_email=email_data['to_email'],
            subject=email_data['subject'],
            body=email_data['body'],
            summary=analysis.get('summary', ''),
            draft_response=analysis.get('draft_response', ''),
            priority=analysis.get('priority', 'medium'),
            status="unread"
        )
        
        doc = email_obj.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        
        await db.emails.insert_one(doc)
        processed_emails.append(email_obj)
    
    await log_activity("Emails fetched", f"Fetched and analyzed {len(emails)} emails")
    
    return processed_emails

@api_router.get("/emails", response_model=List[Email])
async def get_emails():
    emails = await db.emails.find({}, {"_id": 0}).to_list(1000)
    
    for email_item in emails:
        if isinstance(email_item.get('timestamp'), str):
            email_item['timestamp'] = datetime.fromisoformat(email_item['timestamp'])
    
    return emails

@api_router.post("/emails/send")
async def send_email_response(email_response: EmailResponse):
    config_dict = await db.email_configs.find_one({}, {"_id": 0})
    if not config_dict:
        raise HTTPException(status_code=404, detail="Email configuration not found")
    
    if isinstance(config_dict.get('timestamp'), str):
        config_dict['timestamp'] = datetime.fromisoformat(config_dict['timestamp'])
    
    config = EmailConfig(**config_dict)
    
    # Get email
    email_doc = await db.emails.find_one({"id": email_response.email_id}, {"_id": 0})
    if not email_doc:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Send response
    await email_service.send_email(
        config,
        email_doc['from_email'],
        f"Re: {email_doc['subject']}",
        email_response.response_text
    )
    
    # Update status
    await db.emails.update_one(
        {"id": email_response.email_id},
        {"$set": {"status": "responded"}}
    )
    
    await log_activity("Email sent", f"Response sent for: {email_doc['subject']}")
    
    return {"message": "Email sent successfully"}

@api_router.post("/emails/action")
async def email_action(action: EmailAction):
    update_data = {}
    
    if action.action == "archive":
        update_data["status"] = "archived"
    elif action.action == "mark_read":
        update_data["status"] = "read"
    
    await db.emails.update_one(
        {"id": action.email_id},
        {"$set": update_data}
    )
    
    await log_activity("Email action", f"Action '{action.action}' performed on email")
    
    return {"message": "Action completed"}

# Tasks
@api_router.post("/tasks", response_model=Task)
async def create_task(task: TaskCreate):
    task_dict = task.model_dump()
    
    if task.due_date:
        task_dict['due_date'] = datetime.fromisoformat(task.due_date)
    
    task_obj = Task(**task_dict)
    
    doc = task_obj.model_dump()
    doc['assigned_date'] = doc['assigned_date'].isoformat()
    if doc.get('due_date'):
        doc['due_date'] = doc['due_date'].isoformat()
    
    await db.tasks.insert_one(doc)
    
    await log_activity("Task created", f"New task: {task.title}")
    
    return task_obj

@api_router.get("/tasks", response_model=List[Task])
async def get_tasks():
    tasks = await db.tasks.find({}, {"_id": 0}).to_list(1000)
    
    for task in tasks:
        if isinstance(task.get('assigned_date'), str):
            task['assigned_date'] = datetime.fromisoformat(task['assigned_date'])
        if task.get('due_date') and isinstance(task['due_date'], str):
            task['due_date'] = datetime.fromisoformat(task['due_date'])
    
    return tasks

@api_router.put("/tasks/{task_id}")
async def update_task(task_id: str, status: str):
    await db.tasks.update_one(
        {"id": task_id},
        {"$set": {"status": status}}
    )
    
    await log_activity("Task updated", f"Task status changed to: {status}")
    
    return {"message": "Task updated"}

# Calendar
@api_router.post("/calendar", response_model=CalendarEvent)
async def create_event(event: CalendarEventCreate):
    event_dict = event.model_dump()
    event_dict['start_time'] = datetime.fromisoformat(event.start_time)
    event_dict['end_time'] = datetime.fromisoformat(event.end_time)
    
    event_obj = CalendarEvent(**event_dict)
    
    doc = event_obj.model_dump()
    doc['start_time'] = doc['start_time'].isoformat()
    doc['end_time'] = doc['end_time'].isoformat()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    await db.calendar_events.insert_one(doc)
    
    await log_activity("Event created", f"Calendar event: {event.title}")
    
    return event_obj

@api_router.get("/calendar", response_model=List[CalendarEvent])
async def get_events():
    events = await db.calendar_events.find({}, {"_id": 0}).to_list(1000)
    
    for event in events:
        if isinstance(event.get('start_time'), str):
            event['start_time'] = datetime.fromisoformat(event['start_time'])
        if isinstance(event.get('end_time'), str):
            event['end_time'] = datetime.fromisoformat(event['end_time'])
        if isinstance(event.get('timestamp'), str):
            event['timestamp'] = datetime.fromisoformat(event['timestamp'])
    
    return events

# Excel/Data
@api_router.post("/excel/create")
async def create_excel(request: ExcelRequest):
    # Analyze request with LLM
    analysis = await llm_service.process_excel_request(request.request_text)
    
    if not request.data:
        return {
            "message": "Please provide data for Excel file creation",
            "analysis": analysis
        }
    
    file_type = analysis.get('file_type', 'table')
    
    if 'chart' in file_type.lower():
        chart_type = "bar"
        if 'pie' in file_type.lower():
            chart_type = "pie"
        elif 'line' in file_type.lower():
            chart_type = "line"
        
        file_path = await excel_service_instance.create_chart(
            request.request_text[:50],
            request.data,
            chart_type
        )
        file_type_str = "chart"
    else:
        file_path = await excel_service_instance.create_table(
            request.request_text[:50],
            request.data
        )
        file_type_str = "excel"
    
    # Save to database
    excel_obj = ExcelFile(
        name=request.request_text[:100],
        file_path=file_path,
        preview_data={"rows": len(request.data), "columns": len(request.data[0].keys()) if request.data else 0},
        file_type=file_type_str
    )
    
    doc = excel_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.excel_files.insert_one(doc)
    
    await log_activity("Excel file created", f"Created {file_type_str}: {request.request_text[:50]}")
    
    return excel_obj

@api_router.get("/excel", response_model=List[ExcelFile])
async def get_excel_files():
    files = await db.excel_files.find({}, {"_id": 0}).to_list(1000)
    
    for file in files:
        if isinstance(file.get('created_at'), str):
            file['created_at'] = datetime.fromisoformat(file['created_at'])
    
    return files

@api_router.get("/excel/download/{file_id}")
async def download_excel(file_id: str):
    file_doc = await db.excel_files.find_one({"id": file_id}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="File not found")
    
    file_path = Path(file_doc['file_path'])
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(file_path, filename=file_path.name)

# Activity Logs
async def log_activity(action: str, details: str, status: str = "completed"):
    log = ActivityLog(action=action, details=details, status=status)
    doc = log.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.activity_logs.insert_one(doc)

@api_router.get("/logs", response_model=List[ActivityLog])
async def get_logs():
    logs = await db.activity_logs.find({}, {"_id": 0}).sort("timestamp", -1).to_list(100)
    
    for log in logs:
        if isinstance(log.get('timestamp'), str):
            log['timestamp'] = datetime.fromisoformat(log['timestamp'])
    
    return logs

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()