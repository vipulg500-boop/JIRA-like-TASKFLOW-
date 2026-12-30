from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from jose import jwt, JWTError
from datetime import datetime, timedelta, date
from passlib.context import CryptContext
from uuid import UUID, uuid4
from enum import Enum
import psycopg2
import os


# FASTAPI APP INITIALIZATION

app = FastAPI(
    title="Project Management API - Enhanced"
)


# DATABASE CONNECTION

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "auth_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "Vipul123$")

conn = psycopg2.connect(
    host=DB_HOST,
    database=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD
)
conn.autocommit = False
cursor = conn.cursor()


# JWT & SECURITY SETTINGS

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 480  # 8 hours
security = HTTPBearer()


# PASSWORD HASHING

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ENUMS

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    IN_REVIEW = "in_review"
    DONE = "done"

class SprintStatus(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"


# PYDANTIC MODELS


# Authentication Models
class LoginData(BaseModel):
    user_id: str
    password: str

class RegistrationData(BaseModel):
    user_id: str
    password: str
    role: str
    email: Optional[EmailStr] = None
    designation: str

# Role Models
class RoleCreate(BaseModel):
    role_name: str
    description: Optional[str] = None

# Project Models
class ProjectCreate(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

class AssignUser(BaseModel):
    project_id: int
    user_id: str

class ProjectMemberOut(BaseModel):
    user_id: str
    email: Optional[str]
    designation: str
    role: str
    joined_at: datetime

class ProjectOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    owner_id: str
    created_at: datetime
    members: List[ProjectMemberOut]

# Backlog Models
class BacklogCreate(BaseModel):
    title: str
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    labels: Optional[List[str]] = None

class BacklogUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    labels: Optional[List[str]] = None
    status: Optional[TaskStatus] = None

class BacklogPriorityUpdate(BaseModel):
    priority: Priority

class BacklogOut(BaseModel):
    id: UUID
    project_id: int
    title: str
    description: Optional[str]
    assignee_id: Optional[str]
    assignee_name: Optional[str]
    priority: Optional[str]
    status: Optional[str]
    labels: Optional[List[str]]
    created_at: datetime

# Task Models
class TaskCreate(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    labels: Optional[List[str]] = None
    estimated_hours: Optional[float] = 0

class SubTaskCreate(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    labels: Optional[List[str]] = None
    estimated_hours: Optional[float] = 0

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    labels: Optional[List[str]] = None
    status: Optional[TaskStatus] = None
    estimated_hours: Optional[float] = None

class TaskPriorityUpdate(BaseModel):
    priority: Priority

class AssignTask(BaseModel):
    assignee_id: str

# Work Log Models
class WorkLogCreate(BaseModel):
    time_spent_minutes: int
    description: Optional[str] = None

class WorkLogOut(BaseModel):
    id: int
    user_id: str
    user_name: str
    time_spent_minutes: int
    description: Optional[str]
    logged_at: datetime

# Comment Models
class CommentCreate(BaseModel):
    comment: str

class CommentUpdate(BaseModel):
    comment: str

class CommentOut(BaseModel):
    id: int
    user_id: str
    user_name: str
    comment: str
    created_at: datetime
    updated_at: datetime

# Task Output Models with Work Tracking
class SubTaskOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    assignee_id: Optional[str]
    assignee_name: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]
    priority: Optional[str]
    status: Optional[str]
    labels: Optional[List[str]]
    estimated_hours: Optional[float]
    time_spent_minutes: int
    time_remaining_minutes: int
    created_at: datetime

class TaskOut(BaseModel):
    id: int
    project_id: int
    title: str
    description: Optional[str]
    assignee_id: Optional[str]
    assignee_name: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]
    priority: Optional[str]
    status: Optional[str]
    parent_task_id: Optional[int]
    parent_task_title: Optional[str]
    labels: Optional[List[str]]
    estimated_hours: Optional[float]
    time_spent_minutes: int
    time_remaining_minutes: int
    subtasks: Optional[List[SubTaskOut]]
    created_at: datetime

# Sprint Models
class SprintCreate(BaseModel):
    name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date

class SprintOut(BaseModel):
    id: int
    project_id: int
    name: str
    goal: Optional[str]
    start_date: date
    end_date: date
    status: str
    created_at: datetime
    completed_at: Optional[datetime]

class SprintTaskStatusUpdate(BaseModel):
    status: TaskStatus

class SprintCompleteResponse(BaseModel):
    message: str
    completed_tasks: int
    moved_to_backlog: int
    backlog_items: List[dict]


# HELPER FUNCTIONS


def hash_password(password: str):
    """Hash a password using bcrypt"""
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str):
    """Verify a password against a hash"""
    return pwd_context.verify(plain, hashed)

def create_token(user_id: str, role: str):
    """Create JWT token for user"""
    payload = {
        "sub": user_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

def is_project_member(project_id: int, user_id: str):
    """Check if user is a member of the project"""
    cursor.execute(
        "SELECT 1 FROM project_members WHERE project_id=%s AND user_id=%s",
        (project_id, user_id)
    )
    return cursor.fetchone() is not None

def get_user_name(user_id: str):
    """Get username for display"""
    if not user_id:
        return None
    cursor.execute("SELECT user_id FROM users WHERE user_id=%s", (user_id,))
    result = cursor.fetchone()
    return result[0] if result else None

def project_exists(project_id: int):
    """Check if project exists"""
    cursor.execute("SELECT 1 FROM projects WHERE id=%s", (project_id,))
    return cursor.fetchone() is not None

def user_exists(user_id: str):
    """Check if user exists"""
    cursor.execute("SELECT 1 FROM users WHERE user_id=%s", (user_id,))
    return cursor.fetchone() is not None

def get_available_roles():
    """Get list of available roles from roles table"""
    cursor.execute("SELECT role_name FROM roles ORDER BY role_name")
    return [row[0] for row in cursor.fetchall()]

def role_exists(role: str):
    """Check if role exists in roles table"""
    cursor.execute("SELECT 1 FROM roles WHERE role_name=%s", (role,))
    return cursor.fetchone() is not None

def is_backlog_owner_or_assignee(backlog_id: UUID, user_id: str):
    """Check if user created the backlog or is assigned to it"""
    cursor.execute(
        "SELECT user_id, assignee_id FROM backlog WHERE id=%s",
        (str(backlog_id),)
    )
    result = cursor.fetchone()
    if not result:
        return False
    return result[0] == user_id or result[1] == user_id

def is_task_owner_or_assignee(project_id: int, task_id: int, user_id: str):
    """Check if user created the task or is assigned to it"""
    cursor.execute(
        "SELECT user_id, assignee_id FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    result = cursor.fetchone()
    if not result:
        return False
    return result[0] == user_id or result[1] == user_id

def can_modify_comment(comment_id: int, user_id: str, user_role: str):
    """Check if user can modify a comment (admin/manager or owner)"""
    if user_role in ("admin", "manager"):
        return True
    
    cursor.execute(
        "SELECT user_id FROM task_comments WHERE id=%s",
        (comment_id,)
    )
    result = cursor.fetchone()
    return result and result[0] == user_id

def can_change_sprint_task_status(
    current_status: str,
    new_status: str,
    user_role: str,
    is_assigned_user: bool
) -> bool:
    """Validate sprint task status transitions"""
    valid_transitions = {
        "todo": ["in_progress", "completed", "in_review", "done"],
        "in_progress": ["completed", "todo", "in_review", "done"],
        "completed": ["in_review", "in_progress", "todo", "done"],
        "in_review": ["done", "in_progress", "todo", "completed"],
        "done": ["in_progress", "todo", "completed", "in_review"]
    }
    
    return new_status in valid_transitions.get(current_status, [])

def get_time_tracking(project_id: int, task_id: int):
    """Get time spent and remaining for a task"""
    cursor.execute(
        "SELECT get_time_spent(%s, %s), get_time_remaining(%s, %s)",
        (project_id, task_id, project_id, task_id)
    )
    result = cursor.fetchone()
    return {
        "time_spent_minutes": result[0] if result else 0,
        "time_remaining_minutes": result[1] if result else 0
    }


# API ENDPOINTS


@app.get("/")
def home():
    """Root endpoint - API information"""
    return {
        "message": "Project Management API - Enhanced",
        "version": "2.0.0",
        "status": "running",
        "features": [
            "Comments on tasks",
            "Work logs with time tracking",
            "Sprint completion with backlog migration",
            "Role-based access control"
        ],
        "documentation": "/docs"
    }

@app.get("/health")
def health_check():
    """Health check endpoint"""
    try:
        cursor.execute("SELECT 1")
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.utcnow()
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")


# AUTHENTICATION ENDPOINTS


@app.post("/login")
def login(data: LoginData):
    """User login endpoint"""
    cursor.execute(
        "SELECT password, role FROM users WHERE user_id=%s",
        (data.user_id,)
    )
    user = cursor.fetchone()

    if not user or not verify_password(data.password, user[0]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return {
        "token": create_token(data.user_id, user[1]),
        "role": user[1],
        "user_id": data.user_id
    }


# ROLE MANAGEMENT ENDPOINTS (ADMIN ONLY)


@app.get("/roles")
def get_roles(payload=Depends(verify_token)):
    """Get list of available roles (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can view roles")
    
    cursor.execute("SELECT role_name, description, created_at FROM roles ORDER BY role_name")
    roles = cursor.fetchall()
    
    return {
        "roles": [
            {
                "role_name": role[0],
                "description": role[1],
                "created_at": role[2]
            }
            for role in roles
        ]
    }

@app.post("/roles")
def add_role(role_data: RoleCreate, payload=Depends(verify_token)):
    """Add a new role to the system (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can add roles")
    
    if role_exists(role_data.role_name):
        raise HTTPException(status_code=400, detail=f"Role '{role_data.role_name}' already exists")
    
    cursor.execute(
        "INSERT INTO roles (role_name, description) VALUES (%s, %s)",
        (role_data.role_name, role_data.description)
    )
    conn.commit()
    
    return {"message": f"Role '{role_data.role_name}' added successfully"}


# USER MANAGEMENT ENDPOINTS (ADMIN ONLY)


@app.post("/register")
def register_user(data: RegistrationData, payload=Depends(verify_token)):
    """Register a new user (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can register users")

    if user_exists(data.user_id):
        raise HTTPException(status_code=400, detail="User ID already exists")
    
    if not role_exists(data.role):
        available_roles = get_available_roles()
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid role '{data.role}'. Available roles: {', '.join(available_roles)}"
        )

    cursor.execute(
        """
        INSERT INTO users (user_id, password, role, email, designation)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (data.user_id, hash_password(data.password), data.role, data.email, data.designation)
    )
    conn.commit()

    return {"message": "User registered successfully", "user_id": data.user_id}


# PROJECT MANAGEMENT ENDPOINTS


@app.post("/projects")
def create_project(project: ProjectCreate, payload=Depends(verify_token)):
    """Create a new project (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can create projects")

    cursor.execute("SELECT 1 FROM projects WHERE id=%s", (project.id,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Project ID already exists")

    cursor.execute(
        """
        INSERT INTO projects (id, owner_id, name, description)
        VALUES (%s, %s, %s, %s)
        """,
        (project.id, payload["sub"], project.name, project.description)
    )

    cursor.execute(
        "INSERT INTO project_members (project_id, user_id) VALUES (%s, %s)",
        (project.id, payload["sub"])
    )

    conn.commit()
    return {"message": "Project created successfully", "project_id": project.id}

@app.get("/projects", response_model=List[ProjectOut])
def view_projects(payload=Depends(verify_token)):
    """
    View projects
    Admin: See all projects
    Regular users: See only assigned projects
    """
    if payload["role"] == "admin":
        cursor.execute(
            """
            SELECT id, name, description, owner_id, created_at
            FROM projects
            ORDER BY created_at DESC
            """
        )
    else:
        cursor.execute(
            """
            SELECT p.id, p.name, p.description, p.owner_id, p.created_at
            FROM projects p
            INNER JOIN project_members pm ON p.id = pm.project_id
            WHERE pm.user_id = %s
            ORDER BY p.created_at DESC
            """,
            (payload["sub"],)
        )
    
    projects = cursor.fetchall()
    result = []
    
    for project in projects:
        cursor.execute(
            """
            SELECT u.user_id, u.email, u.designation, u.role, pm.joined_at
            FROM project_members pm
            INNER JOIN users u ON pm.user_id = u.user_id
            WHERE pm.project_id = %s
            ORDER BY pm.joined_at
            """,
            (project[0],)
        )
        
        members = cursor.fetchall()
        member_list = [
            ProjectMemberOut(
                user_id=m[0],
                email=m[1],
                designation=m[2],
                role=m[3],
                joined_at=m[4]
            )
            for m in members
        ]
        
        result.append(
            ProjectOut(
                id=project[0],
                name=project[1],
                description=project[2],
                owner_id=project[3],
                created_at=project[4],
                members=member_list
            )
        )
    
    return result

@app.get("/projects/{project_id}", response_model=ProjectOut)
def view_project(project_id: int, payload=Depends(verify_token)):
    """View a specific project"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT id, name, description, owner_id, created_at FROM projects WHERE id=%s",
        (project_id,)
    )
    project = cursor.fetchone()
    
    cursor.execute(
        """
        SELECT u.user_id, u.email, u.designation, u.role, pm.joined_at
        FROM project_members pm
        INNER JOIN users u ON pm.user_id = u.user_id
        WHERE pm.project_id = %s
        ORDER BY pm.joined_at
        """,
        (project_id,)
    )
    
    members = cursor.fetchall()
    member_list = [
        ProjectMemberOut(
            user_id=m[0],
            email=m[1],
            designation=m[2],
            role=m[3],
            joined_at=m[4]
        )
        for m in members
    ]
    
    return ProjectOut(
        id=project[0],
        name=project[1],
        description=project[2],
        owner_id=project[3],
        created_at=project[4],
        members=member_list
    )

@app.post("/projects/assign")
def assign_user(data: AssignUser, payload=Depends(verify_token)):
    """Assign a user to a project (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can assign users to projects")
    
    if not project_exists(data.project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not user_exists(data.user_id):
        raise HTTPException(status_code=404, detail="User not found")
    
    if is_project_member(data.project_id, data.user_id):
        raise HTTPException(status_code=400, detail="User already assigned to this project")

    cursor.execute(
        "INSERT INTO project_members (project_id, user_id) VALUES (%s, %s)",
        (data.project_id, data.user_id)
    )
    conn.commit()

    return {"message": f"User {data.user_id} assigned to project {data.project_id}"}


# BACKLOG ENDPOINTS


@app.post("/projects/{project_id}/backlog")
def add_backlog(project_id: int, task: BacklogCreate, payload=Depends(verify_token)):
    """Add a backlog item to a project"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")

    if task.assignee_id:
        if not user_exists(task.assignee_id):
            raise HTTPException(status_code=404, detail="Assignee user not found")
        if not is_project_member(project_id, task.assignee_id):
            raise HTTPException(status_code=400, detail="Assignee is not a project member")

    backlog_id = uuid4()
    labels_array = task.labels if task.labels else []

    cursor.execute(
        """
        INSERT INTO backlog (id, project_id, user_id, title, description, assignee_id, labels, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (str(backlog_id), project_id, payload["sub"], task.title, task.description, 
         task.assignee_id, labels_array, TaskStatus.TODO.value)
    )
    conn.commit()

    return {"message": "Backlog item added successfully", "backlog_id": str(backlog_id)}

@app.get("/projects/{project_id}/backlogs", response_model=List[BacklogOut])
def view_backlogs(project_id: int, payload=Depends(verify_token)):
    """
    View backlogs in a project
    Admin: See all backlogs
    Regular users: See only backlogs assigned to them
    """
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")

    if payload["role"] == "admin":
        cursor.execute(
            """
            SELECT b.id, b.project_id, b.title, b.description, b.assignee_id, 
                   b.priority, b.labels, b.status, b.created_at
            FROM backlog b
            WHERE b.project_id=%s
            ORDER BY 
                CASE b.priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                    ELSE 5
                END,
                b.created_at DESC
            """,
            (project_id,)
        )
    else:
        cursor.execute(
            """
            SELECT b.id, b.project_id, b.title, b.description, b.assignee_id, 
                   b.priority, b.labels, b.status, b.created_at
            FROM backlog b
            WHERE b.project_id=%s AND b.assignee_id=%s
            ORDER BY 
                CASE b.priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                    ELSE 5
                END,
                b.created_at DESC
            """,
            (project_id, payload["sub"])
        )

    rows = cursor.fetchall()
    return [
        BacklogOut(
            id=row[0],
            project_id=row[1],
            title=row[2],
            description=row[3],
            assignee_id=row[4],
            assignee_name=get_user_name(row[4]),
            priority=row[5],
            status=row[7],
            labels=row[6] if row[6] else [],
            created_at=row[8]
        )
        for row in rows
    ]

@app.put("/backlog/{backlog_id}")
def update_backlog(backlog_id: UUID, task: BacklogUpdate, payload=Depends(verify_token)):
    """Update a backlog item"""
    cursor.execute("SELECT project_id FROM backlog WHERE id=%s", (str(backlog_id),))
    row = cursor.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Backlog not found")

    project_id = row[0]

    if payload["role"] != "admin":
        if not is_project_member(project_id, payload["sub"]):
            raise HTTPException(status_code=403, detail="Access denied: Not a project member")
        if not is_backlog_owner_or_assignee(backlog_id, payload["sub"]):
            raise HTTPException(status_code=403, detail="Access denied: Can only update your own backlogs")

    if task.assignee_id:
        if not user_exists(task.assignee_id):
            raise HTTPException(status_code=404, detail="Assignee user not found")
        if not is_project_member(project_id, task.assignee_id):
            raise HTTPException(status_code=400, detail="Assignee is not a project member")

    updates = []
    params = []
    
    if task.title is not None:
        updates.append("title=%s")
        params.append(task.title)
    if task.description is not None:
        updates.append("description=%s")
        params.append(task.description)
    if task.assignee_id is not None:
        updates.append("assignee_id=%s")
        params.append(task.assignee_id)
    if task.labels is not None:
        updates.append("labels=%s")
        params.append(task.labels)
    if task.status is not None:
        updates.append("status=%s")
        params.append(task.status.value)
    
    if updates:
        params.append(str(backlog_id))
        query = f"UPDATE backlog SET {', '.join(updates)} WHERE id=%s"
        cursor.execute(query, params)
        conn.commit()

    return {"message": "Backlog updated successfully"}

@app.put("/backlog/{backlog_id}/priority")
def update_backlog_priority(backlog_id: UUID, priority_data: BacklogPriorityUpdate, payload=Depends(verify_token)):
    """Update backlog priority (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can update priority")

    cursor.execute("SELECT project_id FROM backlog WHERE id=%s", (str(backlog_id),))
    row = cursor.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Backlog not found")

    cursor.execute(
        "UPDATE backlog SET priority=%s WHERE id=%s",
        (priority_data.priority.value, str(backlog_id))
    )
    conn.commit()

    return {"message": "Backlog priority updated successfully"}

@app.delete("/backlog/{backlog_id}")
def delete_backlog(backlog_id: UUID, payload=Depends(verify_token)):
    """Delete a backlog item"""
    cursor.execute("SELECT project_id, user_id FROM backlog WHERE id=%s", (str(backlog_id),))
    row = cursor.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Backlog not found")

    project_id, creator_id = row[0], row[1]

    if payload["role"] != "admin":
        if not is_project_member(project_id, payload["sub"]):
            raise HTTPException(status_code=403, detail="Access denied: Not a project member")
        if creator_id != payload["sub"]:
            raise HTTPException(status_code=403, detail="Access denied: Can only delete backlogs you created")

    cursor.execute("DELETE FROM backlog WHERE id=%s", (str(backlog_id),))
    conn.commit()

    return {"message": "Backlog deleted successfully"}


# TASK ENDPOINTS


@app.post("/projects/{project_id}/tasks")
def add_task(project_id: int, task: TaskCreate, payload=Depends(verify_token)):
    """Create a parent task in a project"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")

    cursor.execute(
        "SELECT 1 FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task.id)
    )
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Task ID already exists in this project")

    if task.assignee_id:
        if not user_exists(task.assignee_id):
            raise HTTPException(status_code=404, detail="Assignee user not found")
        if not is_project_member(project_id, task.assignee_id):
            raise HTTPException(status_code=400, detail="Assignee is not a project member")

    if task.start_date and task.end_date and task.start_date > task.end_date:
        raise HTTPException(status_code=400, detail="Start date cannot be after end date")

    labels_array = task.labels if task.labels else []

    cursor.execute(
        """
        INSERT INTO tasks (id, project_id, user_id, title, description, assignee_id, 
                          start_date, end_date, parent_task_id, labels, status, estimated_hours)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (task.id, project_id, payload["sub"], task.title, task.description,
         task.assignee_id, task.start_date, task.end_date, None, 
         labels_array, TaskStatus.TODO.value, task.estimated_hours or 0)
    )
    conn.commit()

    return {
        "message": "Parent task created successfully",
        "task_id": task.id,
        "type": "parent_task"
    }

@app.post("/projects/{project_id}/tasks/{parent_task_id}/subtasks")
def add_subtask(project_id: int, parent_task_id: int, subtask: SubTaskCreate, payload=Depends(verify_token)):
    """Add a subtask under a parent task"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")

    cursor.execute(
        "SELECT 1 FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, subtask.id)
    )
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Task ID already exists in this project")

    cursor.execute(
        "SELECT assignee_id FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, parent_task_id)
    )
    parent_task = cursor.fetchone()
    
    if not parent_task:
        raise HTTPException(
            status_code=404,
            detail=f"Parent task with ID {parent_task_id} not found in this project"
        )
    
    if payload["role"] != "admin":
        parent_assignee = parent_task[0]
        
        if parent_assignee != payload["sub"]:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied: You can only add subtasks to tasks assigned to you. Task {parent_task_id} is assigned to {parent_assignee or 'no one'}."
            )

    if subtask.assignee_id:
        if not user_exists(subtask.assignee_id):
            raise HTTPException(status_code=404, detail="Assignee user not found")
        if not is_project_member(project_id, subtask.assignee_id):
            raise HTTPException(status_code=400, detail="Assignee is not a project member")

    if subtask.start_date and subtask.end_date and subtask.start_date > subtask.end_date:
        raise HTTPException(status_code=400, detail="Start date cannot be after end date")

    labels_array = subtask.labels if subtask.labels else []

    cursor.execute(
        """
        INSERT INTO tasks (id, project_id, user_id, title, description, assignee_id, 
                          start_date, end_date, parent_task_id, labels, status, estimated_hours)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (subtask.id, project_id, payload["sub"], subtask.title, subtask.description,
         subtask.assignee_id, subtask.start_date, subtask.end_date, parent_task_id, 
         labels_array, TaskStatus.TODO.value, subtask.estimated_hours or 0)
    )
    conn.commit()

    return {
        "message": "Subtask added successfully",
        "task_id": subtask.id,
        "parent_task_id": parent_task_id,
        "type": "subtask"
    }

@app.get("/projects/{project_id}/tasks", response_model=List[TaskOut])
def view_tasks(project_id: int, payload=Depends(verify_token)):
    """View parent tasks in a project (with their subtasks)"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")

    if payload["role"] == "admin":
        cursor.execute(
            """
            SELECT t.id, t.project_id, t.title, t.description, t.assignee_id,
                   t.start_date, t.end_date, t.priority, t.parent_task_id,
                   pt.title as parent_title, t.labels, t.status, t.created_at, t.estimated_hours
            FROM tasks t
            LEFT JOIN tasks pt ON t.parent_task_id = pt.id AND t.project_id = pt.project_id
            WHERE t.project_id=%s AND t.parent_task_id IS NULL
            ORDER BY 
                CASE t.priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                    ELSE 5
                END,
                t.created_at DESC
            """,
            (project_id,)
        )
    else:
        cursor.execute(
            """
            SELECT t.id, t.project_id, t.title, t.description, t.assignee_id,
                   t.start_date, t.end_date, t.priority, t.parent_task_id,
                   pt.title as parent_title, t.labels, t.status, t.created_at, t.estimated_hours
            FROM tasks t
            LEFT JOIN tasks pt ON t.parent_task_id = pt.id AND t.project_id = pt.project_id
            WHERE t.project_id=%s AND t.parent_task_id IS NULL AND t.assignee_id=%s
            ORDER BY 
                CASE t.priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                    ELSE 5
                END,
                t.created_at DESC
            """,
            (project_id, payload["sub"])
        )
    
    rows = cursor.fetchall()
    result = []
    
    for row in rows:
        time_tracking = get_time_tracking(project_id, row[0])
        
        if payload["role"] == "admin":
            cursor.execute(
                """
                SELECT id, title, description, assignee_id, start_date, end_date,
                       priority, labels, status, created_at, estimated_hours
                FROM tasks
                WHERE project_id=%s AND parent_task_id=%s
                ORDER BY 
                    CASE priority
                        WHEN 'critical' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'medium' THEN 3
                        WHEN 'low' THEN 4
                        ELSE 5
                    END,
                    created_at DESC
                """,
                (project_id, row[0])
            )
        else:
            cursor.execute(
                """
                SELECT id, title, description, assignee_id, start_date, end_date,
                       priority, labels, status, created_at, estimated_hours
                FROM tasks
                WHERE project_id=%s AND parent_task_id=%s AND assignee_id=%s
                ORDER BY 
                    CASE priority
                        WHEN 'critical' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'medium' THEN 3
                        WHEN 'low' THEN 4
                        ELSE 5
                    END,
                    created_at DESC
                """,
                (project_id, row[0], payload["sub"])
            )
        
        subtask_rows = cursor.fetchall()
        subtasks = []
        
        for st in subtask_rows:
            st_time = get_time_tracking(project_id, st[0])
            subtasks.append(
                SubTaskOut(
                    id=st[0],
                    title=st[1],
                    description=st[2],
                    assignee_id=st[3],
                    assignee_name=get_user_name(st[3]),
                    start_date=st[4],
                    end_date=st[5],
                    priority=st[6],
                    status=st[8],
                    labels=st[7] if st[7] else [],
                    estimated_hours=st[10] if st[10] else 0,
                    time_spent_minutes=st_time["time_spent_minutes"],
                    time_remaining_minutes=st_time["time_remaining_minutes"],
                    created_at=st[9]
                )
            )
        
        result.append(
            TaskOut(
                id=row[0],
                project_id=row[1],
                title=row[2],
                description=row[3],
                assignee_id=row[4],
                assignee_name=get_user_name(row[4]),
                start_date=row[5],
                end_date=row[6],
                priority=row[7],
                status=row[11],
                parent_task_id=row[8],
                parent_task_title=row[9],
                labels=row[10] if row[10] else [],
                estimated_hours=row[13] if row[13] else 0,
                time_spent_minutes=time_tracking["time_spent_minutes"],
                time_remaining_minutes=time_tracking["time_remaining_minutes"],
                subtasks=subtasks,
                created_at=row[12]
            )
        )
    
    return result

@app.post("/projects/{project_id}/tasks/{task_id}/assign")
def assign_task(project_id: int, task_id: int, data: AssignTask, payload=Depends(verify_token)):
    """Assign a task or subtask to a user"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT 1 FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Task not found")
    
    if not user_exists(data.assignee_id):
        raise HTTPException(status_code=404, detail="Assignee user not found")
    
    if not is_project_member(project_id, data.assignee_id):
        raise HTTPException(status_code=400, detail="Assignee is not a project member")
    
    cursor.execute(
        "UPDATE tasks SET assignee_id=%s WHERE project_id=%s AND id=%s",
        (data.assignee_id, project_id, task_id)
    )
    conn.commit()
    
    return {"message": f"Task {task_id} assigned to {data.assignee_id}"}

@app.put("/projects/{project_id}/tasks/{task_id}")
def update_task(project_id: int, task_id: int, task: TaskUpdate, payload=Depends(verify_token)):
    """Update a task"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin":
        if not is_project_member(project_id, payload["sub"]):
            raise HTTPException(status_code=403, detail="Access denied: Not a project member")
        if not is_task_owner_or_assignee(project_id, task_id, payload["sub"]):
            raise HTTPException(status_code=403, detail="Access denied: Can only update your own tasks")

    if task.assignee_id:
        if not user_exists(task.assignee_id):
            raise HTTPException(status_code=404, detail="Assignee user not found")
        if not is_project_member(project_id, task.assignee_id):
            raise HTTPException(status_code=400, detail="Assignee is not a project member")

    if task.start_date and task.end_date and task.start_date > task.end_date:
        raise HTTPException(status_code=400, detail="Start date cannot be after end date")

    updates = []
    params = []
    
    if task.status is not None:
        cursor.execute(
            "SELECT status, assignee_id, sprint_id FROM tasks WHERE project_id=%s AND id=%s",
            (project_id, task_id)
        )
        result = cursor.fetchone()
        if result:
            current_status, assignee_id, sprint_id = result

            if sprint_id is not None:
                is_assigned = assignee_id == payload["sub"]

                if not can_change_sprint_task_status(
                    current_status,
                    task.status.value,
                    payload["role"],
                    is_assigned
                ):
                    raise HTTPException(
                        status_code=403,
                        detail="Invalid sprint status transition"
                    )

        updates.append("status=%s")
        params.append(task.status.value)

    if task.title is not None:
        updates.append("title=%s")
        params.append(task.title)
    if task.description is not None:
        updates.append("description=%s")
        params.append(task.description)
    if task.assignee_id is not None:
        updates.append("assignee_id=%s")
        params.append(task.assignee_id)
    if task.start_date is not None:
        updates.append("start_date=%s")
        params.append(task.start_date)
    if task.end_date is not None:
        updates.append("end_date=%s")
        params.append(task.end_date)
    if task.labels is not None:
        updates.append("labels=%s")
        params.append(task.labels)
    if task.estimated_hours is not None:
        updates.append("estimated_hours=%s")
        params.append(task.estimated_hours)

    if updates:
        params.extend([project_id, task_id])
        query = f"UPDATE tasks SET {', '.join(updates)} WHERE project_id=%s AND id=%s"
        cursor.execute(query, params)
        conn.commit()

    return {"message": "Task updated successfully"}

@app.put("/projects/{project_id}/tasks/{task_id}/priority")
def update_task_priority(project_id: int, task_id: int, priority_data: TaskPriorityUpdate, payload=Depends(verify_token)):
    """Update task priority (Admin only)"""
    if payload["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can update priority")

    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")

    cursor.execute(
        "SELECT 1 FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Task not found")

    cursor.execute(
        "UPDATE tasks SET priority=%s WHERE project_id=%s AND id=%s",
        (priority_data.priority.value, project_id, task_id)
    )
    conn.commit()

    return {"message": "Task priority updated successfully"}

@app.delete("/projects/{project_id}/tasks/{task_id}")
def delete_task(project_id: int, task_id: int, payload=Depends(verify_token)):
    """
    Delete a task
    Admin/Manager: Can delete any task
    Regular users: Can only delete tasks they created
    Note: Cannot delete if task has subtasks
    """
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    cursor.execute(
        "SELECT user_id FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    task_row = cursor.fetchone()
    
    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")
    
    creator_id = task_row[0]
    
    # Role-based access control
    if payload["role"] not in ("admin", "manager"):
        if not is_project_member(project_id, payload["sub"]):
            raise HTTPException(status_code=403, detail="Access denied: Not a project member")
        if creator_id != payload["sub"]:
            raise HTTPException(
                status_code=403, 
                detail="Access denied: Only admin, manager, or task creator can delete tasks"
            )

    # Check for subtasks
    cursor.execute(
        "SELECT COUNT(*) FROM tasks WHERE project_id=%s AND parent_task_id=%s",
        (project_id, task_id)
    )
    subtask_count = cursor.fetchone()[0]
    
    if subtask_count > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot delete task with {subtask_count} subtask(s). Delete subtasks first."
        )

    # Delete associated comments
    cursor.execute(
        "DELETE FROM task_comments WHERE project_id=%s AND task_id=%s",
        (project_id, task_id)
    )
    
    # Delete associated work logs
    cursor.execute(
        "DELETE FROM work_logs WHERE project_id=%s AND task_id=%s",
        (project_id, task_id)
    )
    
    # Delete the task
    cursor.execute(
        "DELETE FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    conn.commit()

    return {"message": "Task and associated data deleted successfully"}


# COMMENTS ENDPOINTS


@app.post("/projects/{project_id}/tasks/{task_id}/comments")
def add_comment(project_id: int, task_id: int, comment_data: CommentCreate, payload=Depends(verify_token)):
    """
    Add a comment to a task
    Admin/Manager: Can comment on any task
    Regular users: Can only comment on tasks assigned to them
    """
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT assignee_id FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    task = cursor.fetchone()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Role-based access control
    if payload["role"] not in ("admin", "manager"):
        if task[0] != payload["sub"]:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You can only comment on tasks assigned to you"
            )
    
    cursor.execute(
        """
        INSERT INTO task_comments (project_id, task_id, user_id, comment)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (project_id, task_id, payload["sub"], comment_data.comment)
    )
    comment_id = cursor.fetchone()[0]
    conn.commit()
    
    return {"message": "Comment added successfully", "comment_id": comment_id}

@app.get("/projects/{project_id}/tasks/{task_id}/comments", response_model=List[CommentOut])
def get_comments(project_id: int, task_id: int, payload=Depends(verify_token)):
    """Get all comments for a task"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT 1 FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Task not found")
    
    cursor.execute(
        """
        SELECT id, user_id, comment, created_at, updated_at
        FROM task_comments
        WHERE project_id=%s AND task_id=%s
        ORDER BY created_at DESC
        """,
        (project_id, task_id)
    )
    
    comments = cursor.fetchall()
    return [
        CommentOut(
            id=c[0],
            user_id=c[1],
            user_name=get_user_name(c[1]),
            comment=c[2],
            created_at=c[3],
            updated_at=c[4]
        )
        for c in comments
    ]

@app.put("/projects/{project_id}/tasks/{task_id}/comments/{comment_id}")
def update_comment(
    project_id: int, 
    task_id: int, 
    comment_id: int, 
    comment_data: CommentUpdate, 
    payload=Depends(verify_token)
):
    """
    Update a comment
    Admin/Manager: Can update any comment
    Regular users: Can only update their own comments
    """
    cursor.execute(
        "SELECT user_id FROM task_comments WHERE id=%s AND project_id=%s AND task_id=%s",
        (comment_id, project_id, task_id)
    )
    result = cursor.fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    comment_owner = result[0]
    
    # Role-based access control
    if payload["role"] not in ("admin", "manager"):
        if comment_owner != payload["sub"]:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You can only update your own comments"
            )
    
    cursor.execute(
        "UPDATE task_comments SET comment=%s WHERE id=%s",
        (comment_data.comment, comment_id)
    )
    conn.commit()
    
    return {"message": "Comment updated successfully"}

@app.delete("/projects/{project_id}/tasks/{task_id}/comments/{comment_id}")
def delete_comment(project_id: int, task_id: int, comment_id: int, payload=Depends(verify_token)):
    """
    Delete a comment
    Admin/Manager: Can delete any comment
    Regular users: Can only delete their own comments
    """
    cursor.execute(
        "SELECT user_id FROM task_comments WHERE id=%s AND project_id=%s AND task_id=%s",
        (comment_id, project_id, task_id)
    )
    result = cursor.fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    comment_owner = result[0]
    
    # Role-based access control
    if payload["role"] not in ("admin", "manager"):
        if comment_owner != payload["sub"]:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You can only delete your own comments"
            )
    
    cursor.execute(
        "DELETE FROM task_comments WHERE id=%s",
        (comment_id,)
    )
    conn.commit()
    
    return {"message": "Comment deleted successfully"}


# WORK LOG ENDPOINTS


@app.post("/projects/{project_id}/tasks/{task_id}/worklogs")
def add_work_log(project_id: int, task_id: int, work_log: WorkLogCreate, payload=Depends(verify_token)):
    """
    Log time spent on a task
    Admin/Manager: Can log time on any task
    Regular users: Can only log time on tasks assigned to them
    """
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT assignee_id FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    task = cursor.fetchone()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Role-based access control
    if payload["role"] not in ("admin", "manager"):
        if task[0] != payload["sub"]:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You can only log time on tasks assigned to you"
            )
    
    cursor.execute(
        """
        INSERT INTO work_logs (project_id, task_id, user_id, time_spent_minutes, description)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (project_id, task_id, payload["sub"], work_log.time_spent_minutes, work_log.description)
    )
    log_id = cursor.fetchone()[0]
    conn.commit()
    
    return {"message": "Work log added successfully", "log_id": log_id}

@app.get("/projects/{project_id}/tasks/{task_id}/worklogs", response_model=List[WorkLogOut])
def get_work_logs(project_id: int, task_id: int, payload=Depends(verify_token)):
    """Get all work logs for a task"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT 1 FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Task not found")
    
    cursor.execute(
        """
        SELECT id, user_id, time_spent_minutes, description, logged_at
        FROM work_logs
        WHERE project_id=%s AND task_id=%s
        ORDER BY logged_at DESC
        """,
        (project_id, task_id)
    )
    
    logs = cursor.fetchall()
    return [
        WorkLogOut(
            id=log[0],
            user_id=log[1],
            user_name=get_user_name(log[1]),
            time_spent_minutes=log[2],
            description=log[3],
            logged_at=log[4]
        )
        for log in logs
    ]

@app.get("/projects/{project_id}/tasks/{task_id}/time-summary")
def get_task_time_summary(project_id: int, task_id: int, payload=Depends(verify_token)):
    """Get time tracking summary for a task"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        "SELECT estimated_hours FROM tasks WHERE project_id=%s AND id=%s",
        (project_id, task_id)
    )
    task = cursor.fetchone()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    time_tracking = get_time_tracking(project_id, task_id)
    
    estimated_minutes = (task[0] or 0) * 60
    
    return {
        "task_id": task_id,
        "estimated_minutes": estimated_minutes,
        "estimated_hours": task[0] or 0,
        "time_spent_minutes": time_tracking["time_spent_minutes"],
        "time_spent_hours": round(time_tracking["time_spent_minutes"] / 60, 2),
        "time_remaining_minutes": time_tracking["time_remaining_minutes"],
        "time_remaining_hours": round(time_tracking["time_remaining_minutes"] / 60, 2),
        "percentage_complete": round(
            (time_tracking["time_spent_minutes"] / estimated_minutes * 100) 
            if estimated_minutes > 0 else 0, 
            2
        )
    }


# SPRINT ENDPOINTS


@app.post("/projects/{project_id}/sprints", response_model=SprintOut)
def create_sprint(project_id: int, sprint: SprintCreate, payload=Depends(verify_token)):
    """Create a new sprint (Admin/Manager only)"""
    if payload["role"] not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Only admin or manager can create sprints")
    
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")

    cursor.execute(
        """
        INSERT INTO sprints (project_id, name, goal, start_date, end_date)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, project_id, name, goal, start_date, end_date, status, created_at, completed_at
        """,
        (project_id, sprint.name, sprint.goal, sprint.start_date, sprint.end_date)
    )

    row = cursor.fetchone()
    conn.commit()

    return SprintOut(
        id=row[0],
        project_id=row[1],
        name=row[2],
        goal=row[3],
        start_date=row[4],
        end_date=row[5],
        status=row[6],
        created_at=row[7],
        completed_at=row[8]
    )

@app.get("/projects/{project_id}/sprints", response_model=List[SprintOut])
def get_sprints(project_id: int, payload=Depends(verify_token)):
    """Get all sprints for a project"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        """
        SELECT id, project_id, name, goal, start_date, end_date, status, created_at, completed_at
        FROM sprints
        WHERE project_id=%s
        ORDER BY created_at DESC
        """,
        (project_id,)
    )
    
    sprints = cursor.fetchall()
    return [
        SprintOut(
            id=s[0],
            project_id=s[1],
            name=s[2],
            goal=s[3],
            start_date=s[4],
            end_date=s[5],
            status=s[6],
            created_at=s[7],
            completed_at=s[8]
        )
        for s in sprints
    ]

@app.post("/projects/{project_id}/sprints/{sprint_id}/tasks/{task_id}")
def add_task_to_sprint(project_id: int, sprint_id: int, task_id: int, payload=Depends(verify_token)):
    """Add a task to a sprint (Admin/Manager only)"""
    if payload["role"] not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Only admin or manager can add tasks to sprints")
    
    # Verify sprint exists and is not completed
    cursor.execute(
        "SELECT status FROM sprints WHERE id=%s AND project_id=%s",
        (sprint_id, project_id)
    )
    sprint = cursor.fetchone()
    
    if not sprint:
        raise HTTPException(status_code=404, detail="Sprint not found")
    
    if sprint[0] == "completed":
        raise HTTPException(status_code=400, detail="Cannot add tasks to a completed sprint")

    cursor.execute(
        """
        UPDATE tasks
        SET sprint_id=%s, status='todo'
        WHERE project_id=%s AND id=%s
        """,
        (sprint_id, project_id, task_id)
    )

    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")

    conn.commit()
    return {"message": "Task added to sprint and reset to TODO"}

@app.put("/projects/{project_id}/sprints/{sprint_id}/tasks/{task_id}/status")
def update_sprint_task_status(
    project_id: int, 
    sprint_id: int, 
    task_id: int, 
    status_update: SprintTaskStatusUpdate,
    payload=Depends(verify_token)
):
    """Update task status within a sprint"""
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if payload["role"] != "admin" and not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    cursor.execute(
        """
        SELECT status, assignee_id, sprint_id
        FROM tasks
        WHERE project_id=%s AND id=%s
        """,
        (project_id, task_id)
    )
    
    task_row = cursor.fetchone()
    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")
    
    current_status, assignee_id, task_sprint_id = task_row
    
    if task_sprint_id != sprint_id:
        raise HTTPException(status_code=400, detail="Task is not in this sprint")
    
    is_assigned = assignee_id == payload["sub"]
    new_status = status_update.status.value
    
    if not can_change_sprint_task_status(current_status, new_status, payload["role"], is_assigned):
        raise HTTPException(
            status_code=403,
            detail=f"Cannot transition from '{current_status}' to '{new_status}'"
        )
    
    cursor.execute(
        """
        UPDATE tasks
        SET status=%s
        WHERE project_id=%s AND id=%s
        """,
        (new_status, project_id, task_id)
    )
    
    conn.commit()
    
    return {
        "message": f"Task status updated to '{new_status}'",
        "task_id": task_id,
        "previous_status": current_status,
        "new_status": new_status
    }

@app.get("/projects/{project_id}/sprints/{sprint_id}/board")
def sprint_board(project_id: int, sprint_id: int, payload=Depends(verify_token)):
    """
    Get sprint board view showing tasks organized by status
    Only shows ACTIVE sprints
    """
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not is_project_member(project_id, payload["sub"]):
        raise HTTPException(status_code=403, detail="Access denied: Not a project member")
    
    # Verify sprint exists and get its status
    cursor.execute(
        "SELECT status FROM sprints WHERE id=%s AND project_id=%s",
        (sprint_id, project_id)
    )
    sprint = cursor.fetchone()
    
    if not sprint:
        raise HTTPException(status_code=404, detail="Sprint not found")
    
    # Only show board for active sprints
    if sprint[0] != "active":
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot view board for {sprint[0]} sprint. Only active sprints can be viewed."
        )

    cursor.execute(
        """
        SELECT id, title, assignee_id, status, priority
        FROM tasks
        WHERE project_id=%s AND sprint_id=%s
        ORDER BY 
            CASE priority
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                WHEN 'low' THEN 4
                ELSE 5
            END
        """,
        (project_id, sprint_id)
    )
    
    tasks = cursor.fetchall()
    
    board = {
        "todo": [],
        "in_progress": [],
        "completed": [],
        "in_review": [],
        "done": []
    }
    
    for task in tasks:
        task_data = {
            "id": task[0],
            "title": task[1],
            "assignee_id": task[2],
            "assignee_name": get_user_name(task[2]),
            "status": task[3],
            "priority": task[4]
        }
        
        if task[3] in board:
            board[task[3]].append(task_data)
    
    return board

@app.post("/projects/{project_id}/sprints/{sprint_id}/complete", response_model=SprintCompleteResponse)
def complete_sprint(project_id: int, sprint_id: int, payload=Depends(verify_token)):
    """
    Complete a sprint (Admin/Manager only)
    - Marks sprint as completed
    - Moves incomplete tasks to backlog
    - Returns summary of actions taken
    """
    if payload["role"] not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Only admin or manager can complete sprints")
    
    if not project_exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Verify sprint exists and is active
    cursor.execute(
        "SELECT status FROM sprints WHERE id=%s AND project_id=%s",
        (sprint_id, project_id)
    )
    sprint = cursor.fetchone()
    
    if not sprint:
        raise HTTPException(status_code=404, detail="Sprint not found")
    
    if sprint[0] == "completed":
        raise HTTPException(status_code=400, detail="Sprint is already completed")
    
    # Get all tasks in the sprint
    cursor.execute(
        """
        SELECT id, title, status, assignee_id
        FROM tasks
        WHERE project_id=%s AND sprint_id=%s
        """,
        (project_id, sprint_id)
    )
    
    sprint_tasks = cursor.fetchall()
    
    completed_count = 0
    backlog_count = 0
    backlog_items = []
    
    for task in sprint_tasks:
        task_id, title, status, assignee_id = task
        
        if status == "done":
            completed_count += 1
        else:
            # Move incomplete task to backlog
            backlog_id = uuid4()
            
            cursor.execute(
                """
                INSERT INTO backlog (id, project_id, user_id, title, description, assignee_id, status, priority)
                SELECT %s, project_id, user_id, title, description, assignee_id, 'todo', priority
                FROM tasks
                WHERE project_id=%s AND id=%s
                """,
                (str(backlog_id), project_id, task_id)
            )
            
            # Remove task from sprint
            cursor.execute(
                "UPDATE tasks SET sprint_id=NULL WHERE project_id=%s AND id=%s",
                (project_id, task_id)
            )
            
            backlog_count += 1
            backlog_items.append({
                "backlog_id": str(backlog_id),
                "task_id": task_id,
                "title": title,
                "previous_status": status
            })
    
    # Mark sprint as completed
    cursor.execute(
        """
        UPDATE sprints
        SET status='completed', completed_at=CURRENT_TIMESTAMP
        WHERE id=%s AND project_id=%s
        """,
        (sprint_id, project_id)
    )
    
    conn.commit()
    
    return SprintCompleteResponse(
        message=f"Sprint completed successfully. {completed_count} tasks finished, {backlog_count} moved to backlog.",
        completed_tasks=completed_count,
        moved_to_backlog=backlog_count,
        backlog_items=backlog_items
    )

@app.put("/projects/{project_id}/sprints/{sprint_id}/activate")
def activate_sprint(project_id: int, sprint_id: int, payload=Depends(verify_token)):
    """Activate a planned sprint (Admin/Manager only)"""
    if payload["role"] not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Only admin or manager can activate sprints")
    
    cursor.execute(
        "SELECT status FROM sprints WHERE id=%s AND project_id=%s",
        (sprint_id, project_id)
    )
    sprint = cursor.fetchone()
    
    if not sprint:
        raise HTTPException(status_code=404, detail="Sprint not found")
    
    if sprint[0] != "planned":
        raise HTTPException(status_code=400, detail=f"Cannot activate {sprint[0]} sprint")
    
    cursor.execute(
        "UPDATE sprints SET status='active' WHERE id=%s",
        (sprint_id,)
    )
    conn.commit()
    
    return {"message": "Sprint activated successfully"}


# APPLICATION STARTUP/SHUTDOWN


@app.on_event("shutdown")
def shutdown_event():
    """Close database connection on shutdown"""
    cursor.close()
    conn.close()