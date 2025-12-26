<!-- backend/README.md -->
# Attendance Management API

## Setup Instructions

### Local Development

1. **Install dependencies:**
```bash
cd backend
pip install -r requirements.txt
```

2. **Run the server:**
```bash
python main.py
```

The API will be available at `http://localhost:7860`

### Deploy to Hugging Face Spaces

1. Create a new Space on Hugging Face
2. Select "Docker" as the SDK
3. Upload all backend files
4. The app will automatically deploy

### API Documentation

Once running, visit:
- Swagger UI: `http://localhost:7860/docs`
- ReDoc: `http://localhost:7860/redoc`

### Environment Variables

Create a `.env` file in the backend directory:
```
MONGODB_URI=mongodb+srv://product:0.00@electricaldb.cm1jokr.mongodb.net/?appName=electricaldb
DATABASE_NAME=attendance_management
SECRET_KEY=your-secret-key-here
```

## API Endpoints

### Authentication
- `POST /api/login` - Login with phone number

### Owner
- `POST /api/owner/register` - Register new owner
- `GET /api/owner/{owner_id}` - Get owner details

### Employee
- `POST /api/employee/create` - Create employee
- `GET /api/employee/list/{owner_id}` - List all employees
- `PUT /api/employee/{employee_id}` - Update employee

### Project
- `POST /api/project/create` - Create project/site
- `GET /api/project/list/{owner_id}` - List projects
- `PUT /api/project/{project_id}/status` - Toggle project status

### Attendance
- `POST /api/attendance/checkin` - Check in
- `POST /api/attendance/checkout` - Check out
- `GET /api/attendance/today/{owner_id}` - Today's attendance
- `GET /api/attendance/employee/{employee_id}` - Employee history
- `PUT /api/attendance/{attendance_id}/edit` - Edit attendance

### Work Images
- `POST /api/workimage/upload` - Upload work image
- `GET /api/workimage/attendance/{attendance_id}` - Get attendance images
- `GET /api/workimage/employee/{employee_id}` - Get employee images

### Reports
- `GET /api/reports/employee/{employee_id}/summary` - Work summary
- `GET /api/reports/salary/{employee_id}` - Salary calculation

## Features

✅ Phone number only login (no password)
✅ Auto location detection
✅ Auto project identification based on GPS
✅ Image compression for uploaded photos
✅ Location validation with radius check
✅ Owner can edit attendance
✅ Work summary reports
✅ Automatic salary calculation
✅ Filter by date range
✅ Multi-project support