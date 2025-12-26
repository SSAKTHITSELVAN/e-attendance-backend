from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from typing import Optional, List
from bson import ObjectId
import base64

from config import (
    owners_collection, employees_collection, projects_collection,
    attendance_collection, work_images_collection
)
from models import (
    OwnerRegister, OwnerResponse, EmployeeCreate, EmployeeResponse,
    ProjectCreate, ProjectResponse, CheckIn, CheckOut, AttendanceResponse,
    Login, WorkImageResponse
)
from utils import (
    calculate_distance, is_location_valid, compress_image,
    calculate_work_hours, serialize_doc, get_date_range
)

app = FastAPI(title="Attendance Management API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============= AUTHENTICATION =============

@app.post("/api/login")
async def login(login_data: Login):
    """Login with phone number only (no password)"""
    if login_data.user_type == "owner":
        user = owners_collection.find_one({"phone_number": login_data.phone_number})
        if not user:
            raise HTTPException(status_code=404, detail="Owner not found")
        return {
            "user_id": str(user["_id"]),
            "user_type": "owner",
            "name": user["owner_name"],
            "company": user["company_name"]
        }
    elif login_data.user_type == "employee":
        user = employees_collection.find_one({"phone_number": login_data.phone_number})
        if not user:
            raise HTTPException(status_code=404, detail="Employee not found")
        return {
            "user_id": str(user["_id"]),
            "user_type": "employee",
            "name": user["name"],
            "owner_id": user["owner_id"]
        }
    else:
        raise HTTPException(status_code=400, detail="Invalid user type")

# ============= OWNER ENDPOINTS =============

@app.post("/api/owner/register", response_model=OwnerResponse)
async def register_owner(owner: OwnerRegister):
    """Register new business owner"""
    # Check if phone already exists
    existing = owners_collection.find_one({"phone_number": owner.phone_number})
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    owner_dict = owner.dict()
    owner_dict["created_at"] = datetime.now()
    
    result = owners_collection.insert_one(owner_dict)
    owner_dict["id"] = str(result.inserted_id)
    
    return owner_dict

@app.get("/api/owner/{owner_id}")
async def get_owner(owner_id: str):
    """Get owner details"""
    owner = owners_collection.find_one({"_id": ObjectId(owner_id)})
    if not owner:
        raise HTTPException(status_code=404, detail="Owner not found")
    return serialize_doc(owner)

# ============= EMPLOYEE ENDPOINTS =============

@app.post("/api/employee/create", response_model=EmployeeResponse)
async def create_employee(employee: EmployeeCreate):
    """Owner creates new employee"""
    # Check if phone already exists
    existing = employees_collection.find_one({"phone_number": employee.phone_number})
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    employee_dict = employee.dict()
    employee_dict["created_at"] = datetime.now()
    
    result = employees_collection.insert_one(employee_dict)
    employee_dict["id"] = str(result.inserted_id)
    
    return employee_dict

@app.get("/api/employee/list/{owner_id}")
async def list_employees(owner_id: str):
    """Get all employees for an owner"""
    employees = list(employees_collection.find({"owner_id": owner_id}))
    return [serialize_doc(emp) for emp in employees]

@app.get("/api/employee/{employee_id}")
async def get_employee(employee_id: str):
    """Get employee details"""
    employee = employees_collection.find_one({"_id": ObjectId(employee_id)})
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return serialize_doc(employee)

@app.put("/api/employee/{employee_id}")
async def update_employee(employee_id: str, employee: EmployeeCreate):
    """Update employee details"""
    result = employees_collection.update_one(
        {"_id": ObjectId(employee_id)},
        {"$set": employee.dict()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Employee not found")
    return {"message": "Employee updated successfully"}

# ============= PROJECT ENDPOINTS =============

@app.post("/api/project/create", response_model=ProjectResponse)
async def create_project(project: ProjectCreate):
    """Owner creates new project/site"""
    project_dict = project.dict()
    project_dict["created_at"] = datetime.now()
    
    result = projects_collection.insert_one(project_dict)
    project_dict["id"] = str(result.inserted_id)
    
    return project_dict

@app.get("/api/project/list/{owner_id}")
async def list_projects(owner_id: str, active_only: bool = False):
    """Get all projects for an owner"""
    query = {"owner_id": owner_id}
    if active_only:
        query["is_active"] = True
    
    projects = list(projects_collection.find(query))
    return [serialize_doc(proj) for proj in projects]

@app.put("/api/project/{project_id}/status")
async def toggle_project_status(project_id: str, is_active: bool):
    """Activate/Deactivate project"""
    result = projects_collection.update_one(
        {"_id": ObjectId(project_id)},
        {"$set": {"is_active": is_active}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "Project status updated"}

# ============= ATTENDANCE ENDPOINTS =============

@app.post("/api/attendance/checkin")
async def check_in(checkin: CheckIn):
    """Employee checks in - Auto-detects nearest project"""
    
    # Validate GPS coordinates
    if not checkin.latitude or not checkin.longitude:
        raise HTTPException(
            status_code=400,
            detail="Location not captured. Please enable GPS and try again."
        )
    
    # Get employee
    employee = employees_collection.find_one({"_id": ObjectId(checkin.employee_id)})
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Get all active projects for this owner
    active_projects = list(projects_collection.find({
        "owner_id": employee["owner_id"],
        "is_active": True
    }))
    
    if not active_projects:
        raise HTTPException(
            status_code=400,
            detail="No active projects found. Please contact your owner to create projects."
        )
    
    # Auto-detect project based on location
    matched_project = None
    nearest_project = None
    nearest_distance = float('inf')
    
    for project in active_projects:
        distance = calculate_distance(
            checkin.latitude, checkin.longitude,
            project["latitude"], project["longitude"]
        )
        
        # Check if within project radius
        if distance <= project["radius"]:
            matched_project = project
            matched_project["distance"] = distance
            break  # Found a match within radius
        
        # Track nearest project for better error message
        if distance < nearest_distance:
            nearest_distance = distance
            nearest_project = project
    
    # If no project matched within radius
    if not matched_project:
        if nearest_project:
            raise HTTPException(
                status_code=400,
                detail=f"You are {int(nearest_distance)}m away from nearest project '{nearest_project['project_name']}' (allowed: {nearest_project['radius']}m). Please move closer to the project site."
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="No active projects found nearby. Please enable GPS and move to a project site."
            )
    
    # Use the matched project
    project = matched_project
    checkin.project_id = str(project["_id"])
    
    distance = calculate_distance(
        checkin.latitude, checkin.longitude,
        project["latitude"], project["longitude"]
    )
    
    location_valid = distance <= project["radius"]
    
    # Check if already checked in today
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    existing = attendance_collection.find_one({
        "employee_id": checkin.employee_id,
        "check_in_time": {"$gte": today_start},
        "status": "checked_in"
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Already checked in today")
    
    attendance_dict = {
        "employee_id": checkin.employee_id,
        "employee_name": employee["name"],
        "project_id": checkin.project_id,
        "project_name": project["project_name"],
        "check_in_time": datetime.now(),
        "check_in_location": {
            "latitude": checkin.latitude,
            "longitude": checkin.longitude,
            "valid": location_valid,
            "distance": round(distance, 2)
        },
        "check_out_time": None,
        "check_out_location": None,
        "total_hours": 0,
        "status": "checked_in"
    }
    
    result = attendance_collection.insert_one(attendance_dict)
    attendance_dict["id"] = str(result.inserted_id)
    
    return serialize_doc(attendance_dict)

@app.post("/api/attendance/checkout")
async def check_out(checkout: CheckOut):
    """Employee checks out"""
    attendance = attendance_collection.find_one({"_id": ObjectId(checkout.attendance_id)})
    if not attendance:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    
    if attendance["status"] == "checked_out":
        raise HTTPException(status_code=400, detail="Already checked out")
    
    # Get project for location validation
    project = projects_collection.find_one({"_id": ObjectId(attendance["project_id"])})
    distance = calculate_distance(
        checkout.latitude, checkout.longitude,
        project["latitude"], project["longitude"]
    )
    
    location_valid = distance <= project["radius"]
    checkout_time = datetime.now()
    total_hours = calculate_work_hours(attendance["check_in_time"], checkout_time)
    
    attendance_collection.update_one(
        {"_id": ObjectId(checkout.attendance_id)},
        {"$set": {
            "check_out_time": checkout_time,
            "check_out_location": {
                "latitude": checkout.latitude,
                "longitude": checkout.longitude,
                "valid": location_valid,
                "distance": round(distance, 2)
            },
            "total_hours": total_hours,
            "status": "checked_out"
        }}
    )
    
    return {"message": "Checked out successfully", "total_hours": total_hours}

@app.get("/api/attendance/today/{owner_id}")
async def get_today_attendance(owner_id: str):
    """Get today's attendance for all employees"""
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Get all employees for this owner
    employees = list(employees_collection.find({"owner_id": owner_id}))
    employee_ids = [str(emp["_id"]) for emp in employees]
    
    attendance_records = list(attendance_collection.find({
        "employee_id": {"$in": employee_ids},
        "check_in_time": {"$gte": today_start}
    }).sort("check_in_time", -1))
    
    return [serialize_doc(record) for record in attendance_records]

@app.get("/api/attendance/employee/{employee_id}")
async def get_employee_attendance(
    employee_id: str,
    period: str = "month",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """Get attendance history for an employee"""
    start, end = get_date_range(
        period,
        datetime.fromisoformat(start_date) if start_date else None,
        datetime.fromisoformat(end_date) if end_date else None
    )
    
    records = list(attendance_collection.find({
        "employee_id": employee_id,
        "check_in_time": {"$gte": start, "$lte": end}
    }).sort("check_in_time", -1))
    
    return [serialize_doc(record) for record in records]

@app.put("/api/attendance/{attendance_id}/edit")
async def edit_attendance(attendance_id: str, check_in_time: Optional[datetime] = None, check_out_time: Optional[datetime] = None):
    """Owner can edit employee attendance"""
    update_fields = {}
    if check_in_time:
        update_fields["check_in_time"] = check_in_time
    if check_out_time:
        update_fields["check_out_time"] = check_out_time
    
    if check_in_time and check_out_time:
        update_fields["total_hours"] = calculate_work_hours(check_in_time, check_out_time)
    
    result = attendance_collection.update_one(
        {"_id": ObjectId(attendance_id)},
        {"$set": update_fields}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Attendance not found")
    
    return {"message": "Attendance updated successfully"}

# ============= WORK IMAGES ENDPOINTS =============

@app.post("/api/workimage/upload")
async def upload_work_image(
    attendance_id: str = Form(...),
    employee_id: str = Form(...),
    image: str = Form(...)
):
    """Employee uploads work image after check-in"""
    # Check if checked in
    attendance = attendance_collection.find_one({"_id": ObjectId(attendance_id)})
    if not attendance:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    
    if attendance["status"] != "checked_in":
        raise HTTPException(status_code=400, detail="Can only upload images after check-in")
    
    # Compress image
    compressed_image = compress_image(image, quality=60, max_size=(1024, 1024))
    
    image_dict = {
        "attendance_id": attendance_id,
        "employee_id": employee_id,
        "image_data": compressed_image,
        "uploaded_at": datetime.now()
    }
    
    result = work_images_collection.insert_one(image_dict)
    
    return {
        "id": str(result.inserted_id),
        "message": "Image uploaded successfully"
    }

@app.get("/api/workimage/attendance/{attendance_id}")
async def get_attendance_images(attendance_id: str):
    """Get all images for a specific attendance/day"""
    images = list(work_images_collection.find({"attendance_id": attendance_id}))
    return [serialize_doc(img) for img in images]

@app.get("/api/workimage/employee/{employee_id}")
async def get_employee_images(
    employee_id: str,
    date: Optional[str] = None
):
    """Get images for employee on specific date"""
    query = {"employee_id": employee_id}
    
    if date:
        target_date = datetime.fromisoformat(date)
        start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start.replace(hour=23, minute=59, second=59)
        
        # Get attendance for that date
        attendance = attendance_collection.find_one({
            "employee_id": employee_id,
            "check_in_time": {"$gte": start, "$lte": end}
        })
        
        if attendance:
            query["attendance_id"] = str(attendance["_id"])
    
    images = list(work_images_collection.find(query))
    return [serialize_doc(img) for img in images]

# ============= REPORTS & ANALYTICS =============

@app.get("/api/reports/employee/{employee_id}/summary")
async def get_employee_summary(employee_id: str, period: str = "month"):
    """Get work summary for employee"""
    start, end = get_date_range(period)
    
    records = list(attendance_collection.find({
        "employee_id": employee_id,
        "check_in_time": {"$gte": start, "$lte": end}
    }))
    
    total_days = len(records)
    total_hours = sum(record.get("total_hours", 0) for record in records)
    
    # Group by project
    projects_worked = {}
    for record in records:
        proj_name = record["project_name"]
        if proj_name not in projects_worked:
            projects_worked[proj_name] = {"days": 0, "hours": 0}
        projects_worked[proj_name]["days"] += 1
        projects_worked[proj_name]["hours"] += record.get("total_hours", 0)
    
    return {
        "employee_id": employee_id,
        "period": period,
        "total_days_worked": total_days,
        "total_hours": round(total_hours, 2),
        "average_hours_per_day": round(total_hours / total_days, 2) if total_days > 0 else 0,
        "projects_worked": projects_worked
    }

@app.get("/api/reports/salary/{employee_id}")
async def calculate_salary(
    employee_id: str,
    hourly_rate: float = 100.0,
    period: str = "month"
):
    """Calculate salary for employee"""
    start, end = get_date_range(period)
    
    records = list(attendance_collection.find({
        "employee_id": employee_id,
        "check_in_time": {"$gte": start, "$lte": end}
    }))
    
    total_hours = sum(record.get("total_hours", 0) for record in records)
    total_salary = total_hours * hourly_rate
    
    return {
        "employee_id": employee_id,
        "period": period,
        "total_hours": round(total_hours, 2),
        "hourly_rate": hourly_rate,
        "total_salary": round(total_salary, 2),
        "days_worked": len(records)
    }

@app.get("/")
async def root():
    return {
        "message": "Attendance Management API",
        "version": "1.0.0",
        "status": "active"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)