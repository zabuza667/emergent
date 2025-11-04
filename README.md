# AI-Powered Administrative Assistant

A comprehensive full-stack AI-powered administrative assistant application that autonomously handles all tasks of an administrative/management assistant, using free tools with no vendor lock-in.

## 🌟 Features

### 1. **Task Management**
- Handle daily administrative tasks
- Manage calendars (schedule appointments, send reminders)
- Track expenses, invoices, and budgets
- Kanban-style task board (To Do, In Validation, Done)
- Priority levels (Low, Medium, High)

### 2. **Email Management** 
- Integrate with any email provider via IMAP/SMTP (Gmail, Outlook, Yahoo, etc.)
- Autonomously analyze incoming emails using AI (GPT-4o)
- Generate concise summaries with key points
- Propose professional draft responses based on email content
- Human validation required before sending
- Archive and status management

### 3. **Excel/Data Management**
- Create and manage Excel files (.xlsx) locally
- Generate structured tables with formatting
- Create visualizations (bar charts, pie charts, line charts)
- AI-powered analysis of data requests
- Preview and download capabilities

### 4. **Calendar**
- Visual calendar with date picker
- Schedule events with reminders
- View upcoming events
- Time-based notifications

### 5. **Activity Logs**
- Real-time logging of all AI actions
- Timestamps and status tracking
- Detailed audit trail

### 6. **Bilingual Support** 🌐
- Full English and French support
- Easy language toggle
- All UI elements and AI outputs are bilingual

## 🚀 Technology Stack

### Backend
- **Framework**: FastAPI (Python)
- **Database**: MongoDB (Motor for async operations)
- **AI/LLM**: Emergent LLM Key with GPT-4o/Claude Sonnet 4
- **Email**: Python imaplib/smtplib (IMAP/SMTP)
- **Excel**: openpyxl, pandas, matplotlib, seaborn
- **Storage**: Local filesystem

### Frontend
- **Framework**: React 19
- **Styling**: Tailwind CSS
- **UI Components**: Shadcn UI
- **Icons**: Lucide React
- **Routing**: React Router v7
- **Notifications**: Sonner

## 📦 Installation & Setup

### Prerequisites
- Node.js 18+
- Python 3.11+
- MongoDB (running locally)
- Yarn package manager

### Environment Variables

#### Backend (.env)
```env
MONGO_URL="mongodb://localhost:27017"
DB_NAME="admin_assistant_db"
CORS_ORIGINS="*"
EMERGENT_LLM_KEY=sk-emergent-d19Fe289e9d706423C
```

#### Frontend (.env)
```env
REACT_APP_BACKEND_URL=https://your-domain.com
```

### Backend Installation
```bash
cd backend
pip install -r requirements.txt
```

### Frontend Installation
```bash
cd frontend
yarn install
```

### Running the Application

#### Start Backend
```bash
cd backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

#### Start Frontend
```bash
cd frontend
yarn start
```

The application will be available at `http://localhost:3000`

## 📧 Email Configuration

To use the email features:

1. Navigate to **Emails** page
2. Click on **Email Configuration** (⚙️ icon)
3. Enter your email provider's settings:

### Gmail Example
```
IMAP Server: imap.gmail.com
IMAP Port: 993
SMTP Server: smtp.gmail.com
SMTP Port: 465
Email: your-email@gmail.com
Password: your-app-password
```

**Note**: For Gmail, you need to generate an [App Password](https://support.google.com/accounts/answer/185833)

### Outlook Example
```
IMAP Server: imap-mail.outlook.com
IMAP Port: 993
SMTP Server: smtp-mail.outlook.com
SMTP Port: 587
Email: your-email@outlook.com
Password: your-password
```

## 🎯 Usage Guide

### Dashboard
- View statistics: unread emails, upcoming events, pending tasks, Excel files
- Quick actions for common tasks
- Real-time activity feed

### Email Workflow
1. Configure your email settings
2. Click "Fetch Emails" to retrieve and analyze emails
3. AI automatically generates summaries and draft responses
4. Review and edit draft responses
5. Approve to send or archive emails

### Task Management
1. Create new tasks with title, description, type, and priority
2. Drag tasks between columns (To Do → In Validation → Done)
3. Set due dates and track progress

### Calendar
1. Select a date on the calendar
2. Create events with start/end times
3. Set reminders (in minutes before event)
4. View all upcoming events

### Excel/Data
1. Click "Create New File"
2. Describe what you need (e.g., "Sales report Q4" or "Expense pie chart")
3. Provide data in JSON format (or use sample data)
4. AI analyzes and creates appropriate table or chart
5. Preview and download files

### Activity Logs
- Monitor all AI actions in real-time
- Track completed, pending, and failed operations
- Full audit trail with timestamps

## 🌐 Language Toggle

Click the globe icon (🌐) at the bottom of the sidebar to switch between:
- **English** (EN)
- **Français** (FR)

All interface elements and labels update immediately.

## 🎨 Design Features

- **Modern UI**: Clean, minimalist design inspired by Notion and Trello
- **Responsive**: Works on mobile, tablet, and desktop
- **Accessible**: High contrast, large text, keyboard navigation
- **Smooth Animations**: Transitions and hover effects
- **Color-Coded**: Blue (Emails), Green (Excel), Purple (Calendar), etc.
- **Icons**: Material Design icons and emojis for clarity

## 🔒 Privacy & Security

- **No Vendor Lock-in**: All tools are free and open-source
- **Local Storage**: Excel files stored locally on your server
- **Secure Email**: IMAP/SMTP over SSL/TLS
- **Environment Variables**: Sensitive data stored in .env files
- **Human Validation**: Critical actions require approval

## 🚢 Deployment

This application is designed to be deployed on free hosting platforms:

### Recommended Platforms
- **Vercel** (Frontend)
- **Railway/Render** (Backend)
- **MongoDB Atlas** (Database - free tier)

### Deployment Steps
1. Push code to GitHub
2. Connect repository to Vercel (frontend)
3. Deploy backend to Railway/Render
4. Update environment variables
5. Test all features

## 📊 AI Capabilities

The AI assistant uses **Emergent LLM Key** with access to:
- **GPT-4o** (OpenAI) - Primary model
- **Claude Sonnet 4** (Anthropic) - Fallback option

### AI Features
- Email analysis and summarization
- Professional response generation
- Data analysis for Excel requests
- Intelligent task categorization
- Natural language understanding

## 🛠️ Development

### Project Structure
```
/app
├── backend/
│   ├── server.py          # Main FastAPI application
│   ├── storage/           # Local file storage
│   └── .env              # Environment variables
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   ├── context/      # Language context
│   │   └── utils/        # API client, translations
│   └── public/           # Static assets
└── README.md
```

### Adding New Features
1. Backend: Add routes to `server.py`
2. Frontend: Create components in `/components` or pages in `/pages`
3. Translations: Update `/utils/translations.js`
4. Test thoroughly

## 📝 API Endpoints

### Email
- `POST /api/email-config` - Save email configuration
- `GET /api/email-config` - Get email configuration
- `POST /api/emails/fetch` - Fetch and analyze emails
- `GET /api/emails` - Get all emails
- `POST /api/emails/send` - Send email response
- `POST /api/emails/action` - Archive or mark as read

### Tasks
- `POST /api/tasks` - Create task
- `GET /api/tasks` - Get all tasks
- `PUT /api/tasks/{task_id}` - Update task status

### Calendar
- `POST /api/calendar` - Create event
- `GET /api/calendar` - Get all events

### Excel
- `POST /api/excel/create` - Create Excel file or chart
- `GET /api/excel` - Get all files
- `GET /api/excel/download/{file_id}` - Download file

### Logs
- `GET /api/logs` - Get activity logs

## 🤝 Support

For issues or questions:
1. Check the documentation above
2. Review error logs in the Activity Logs page
3. Verify email configuration settings
4. Ensure all environment variables are set correctly

## 📄 License

This project is free to use and modify. No vendor lock-in - all tools used are free and open-source.

## 🎉 Credits

Built with:
- FastAPI, React, MongoDB
- Emergent LLM integration
- Shadcn UI components
- Lucide icons

---

**Made with ❤️ by Emergent AI**
