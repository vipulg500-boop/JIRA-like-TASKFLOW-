# Copilot Instructions - SmartBorn FastAPI Project Management API

## Project Overview

A FastAPI-based project management system with role-based access control, featuring projects, tasks, backlogs, sprints, and team collaboration. Single-file monolithic architecture (`main.py`) with PostgreSQL backend.

## Architecture & Key Components

### Core Structure
- **main.py** (1477 lines): Monolithic FastAPI application containing all routes, models, database logic, and security
- **Database**: PostgreSQL with direct `psycopg2` connections (global `conn`, `cursor` objects)
- **Authentication**: JWT tokens (HS256, 8-hour expiry) with role-based access control

### Domain Models & Enums
- **Enums**: `Priority` (low/medium/high/critical), `TaskStatus` (todo/in_progress/completed/in_review/done)
- **Core Models**: Projects → Tasks → SubTasks, Backlogs, Sprints
- **Pydantic Models**: Separate request (`*Create`, `*Update`) and response (`*Out`) models

### Key Tables & Relationships
- Users with roles (admin, manager, tester, regular)
- Projects with project_members (many-to-many)
- Tasks with parent_task_id (self-referential, creates task hierarchy)
- Backlogs tied to projects
- Sprints with task status workflows
- Roles table (managed dynamically)

## Critical Developer Workflows

### Setup & Running
1. **Database Setup**: Requires PostgreSQL with tables for users, projects, tasks, subtasks, backlogs, sprints, roles, project_members
2. **Environment Variables**: `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `JWT_SECRET_KEY`
3. **Dependencies**: FastAPI, psycopg2, pydantic, python-jose, passlib, email-validator
4. **Start Server**: `uvicorn main:app --reload` on port 8000
5. **Helper Scripts**: `hash_pwd.py` and `reset_admin_pwd.py` for password management

### Password Management
- Uses bcrypt hashing via passlib (`pwd_context`)
- Utility scripts exist for hashing passwords and resetting admin credentials—always run these to set up initial users

## Project-Specific Patterns & Conventions

### Authorization Pattern
- **Role-based**: Check `payload["role"] == "admin"` or specific roles (manager, tester)
- **Project Access**: Verify membership via `is_project_member()` helper for non-admins
- **Ownership Check**: Use `is_task_owner_or_assignee()` for task-level permissions
- **Custom Workflows**: `can_change_sprint_task_status()` enforces state transitions (assignee can move todo→in_progress→completed; reviewers can move completed→in_review→done/in_progress)

### Database Patterns
- **Direct SQL**: All queries use raw SQL with `cursor.execute()` and manual commit (`conn.commit()`)—no ORM
- **Error Handling**: Minimal; mostly relies on PostgreSQL constraints. Always catch `cursor.fetchone()` null cases
- **Transactions**: Set `conn.autocommit = False` at startup; manually commit after writes
- **UUID Handling**: Backlogs use UUID as string (`str(backlog_id)`) when querying

### Validation Patterns
- Helper functions (`user_exists()`, `project_exists()`, `role_exists()`, `is_project_member()`) should precede main logic
- Raise `HTTPException` with specific status codes (400 for bad requests, 403 for forbidden, 404 for not found, 401 for auth)
- Validate enum values match task status/priority before database operations

### API Response Structure
- Success responses include `message` field and relevant IDs/objects
- List endpoints return wrapped object (`{"roles": [...]}`) or direct list depending on model
- Timestamp fields use `datetime` (auto-serialized) or `date` objects

## Integration Points & Data Flows

### Task Hierarchy Flow
1. Projects contain tasks; tasks can have subtasks (parent_task_id)
2. Subtasks inherit some properties from parent but have independent status/assignments
3. When adding task to sprint, status resets to "todo" (`add_task_to_sprint`)
4. Sprint board groups tasks by status for kanban-style view

### Backlog to Sprint Flow
- Backlogs are separate from sprints (not auto-promoted)
- Backlog items have assignees and status but aren't sprint-bound initially
- Manual task creation in sprints; backlogs serve as unscheduled work pool

### Authorization Cascades
- Project owner (creator) is automatically a project member
- Admins bypass all project membership checks
- Team members can only view/edit resources within their projects (except admin override)

## Common Pitfalls & Edge Cases

1. **Manual Commits**: Any INSERT/UPDATE/DELETE requires explicit `conn.commit()` or changes won't persist
2. **Project ID Conflicts**: TaskCreate model requires manual `id` field—must be unique before insert
3. **Subtask Deletion**: Tasks with subtasks cannot be deleted; error lists subtask count
4. **Status Transitions**: Sprint tasks have strict state machine; check `can_change_sprint_task_status()` before allowing updates
5. **Member Queries**: Always JOIN with project_members table for role/email info; fetchone() returns tuple, not object
6. **Role Existence**: New roles must be added to roles table first or registration fails

## Testing & Validation Entry Points

- **Health Check**: GET `/health` verifies database connectivity
- **Auth Test**: POST `/login` with valid credentials returns JWT token
- **Role Admin Flow**: GET `/roles` (admin), POST `/roles` (admin), then register users with valid role
- **Project Workflow**: Create project → assign members → create tasks/sprints → manage task status
