# Implementation Plan: PDF Reports & User Authentication

**Last Updated:** March 7, 2026
**Status:** Planning Phase

## Executive Summary

This document outlines the implementation plan for adding two major features to the Code Repository Analyzer:
1. **PDF Report Generation** - Export analysis reports as professionally formatted PDFs
2. **User Authentication & Persistent Sessions** - Multi-user support with database persistence

---

## User Preferences & Decisions

Based on planning discussions, the following choices were made:

- **Database**: Start with SQLite, migrate to PostgreSQL later
- **Auth Mode**: Demo mode + Auth mode (allow anonymous users to try the app)
- **Implementation Order**: PDF first (quick win), then Auth
- **PDF Theme**: Match current UI theme and branding

---

## Current Application State

### Architecture
- **Backend**: FastAPI with async operations
- **Session Storage**: In-memory dictionary (ephemeral, lost on restart)
- **Reports**: Markdown with base64-embedded screenshots
- **Screenshots**: Playwright + Pygments for syntax highlighting
- **Authentication**: None
- **Database**: None

### Key Files
- `app/services/markdown_service.py` - Report generation
- `app/services/agent_service.py` - Session management (in-memory)
- `app/services/screenshot_service.py` - Code screenshot generation
- `app/api/repos.py` - Repository session endpoints
- `app/api/questions.py` - Q&A endpoints
- `app/api/reports.py` - Report generation endpoints
- `app/templates/index.html` - HTMX frontend

### Session Storage (Current)
```python
# In agent_service.py
class AgentService:
    def __init__(self):
        self.sessions: dict[str, AnalysisSession] = {}  # In-memory only
```

---

## Phase 1: PDF Export Feature

**Timeline:** 2-3 days (~8-10 hours)
**Complexity:** Medium
**Risk:** Low (purely additive, no breaking changes)

### Why WeasyPrint?

After researching Python PDF libraries for 2025, WeasyPrint is the best choice because:
- Converts HTML/CSS directly to PDF (no browser needed)
- Excellent image preservation quality
- Supports CSS Paged Media for professional layouts
- Works perfectly with existing Playwright + Pygments workflow
- Lighter weight than browser-based solutions (pdfkit/wkhtmltopdf)

### Step 1.1: Add Dependencies (30 minutes)

**Update `requirements.txt`:**
```txt
# Existing dependencies...

# NEW: PDF Generation
weasyprint==62.3
markdown2==2.5.1
```

**Installation:**
```bash
pip install weasyprint==62.3 markdown2==2.5.1
playwright install  # If not already done
```

### Step 1.2: Create PDF Service (3-4 hours)

**New file:** `app/services/pdf_service.py`

**Responsibilities:**
- Convert Markdown to HTML
- Apply CSS styling matching current UI theme
- Embed base64 screenshots (already generated)
- Use WeasyPrint to render PDF
- Support custom headers/footers with page numbers

**CSS Template Structure:**
```css
@page {
  size: A4;
  margin: 2cm;
  @top-center {
    content: "Repository Analysis Report";
    font-size: 10pt;
    color: #666;
  }
  @bottom-right {
    content: "Page " counter(page) " of " counter(pages);
    font-size: 10pt;
  }
}

body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  line-height: 1.6;
  color: #333;
}

/* Match current UI theme colors */
h1, h2 { color: var(--primary-color); }
pre, code {
  background: #f5f5f5;
  page-break-inside: avoid;
}
img {
  max-width: 100%;
  page-break-inside: avoid;
}
```

**Key Methods:**
```python
class PDFService:
    async def generate_pdf(
        self,
        markdown_content: str,
        output_path: Path,
        title: str = "Repository Analysis Report",
        theme: str = "default"
    ) -> Path:
        """Convert Markdown to PDF with embedded images."""
        # 1. Convert Markdown to HTML using markdown2
        # 2. Apply CSS template
        # 3. Render PDF using WeasyPrint
        # 4. Return path to generated PDF
```

### Step 1.3: Extend Report Endpoints (1-2 hours)

**Modify:** `app/api/reports.py`

**New endpoint:**
```python
@router.post("/generate-pdf")
async def generate_pdf_report(request: GenerateReportRequest):
    """Generate PDF report for a session."""
    # Similar to generate_report() but returns PDF
    pass
```

**Update existing endpoint:**
```python
@router.post("/generate")
async def generate_report(
    request: GenerateReportRequest,
    format: str = "markdown"  # NEW: "markdown" | "pdf" | "both"
):
    """Generate report in specified format(s)."""
    pass
```

**Response types:**
- Markdown: JSON with `{filename, size_bytes, path}`
- PDF: `FileResponse` with `Content-Type: application/pdf`
- Both: JSON with paths to both files

### Step 1.4: Update Markdown Service (1 hour)

**Modify:** `app/services/markdown_service.py`

**Add method:**
```python
def generate_html(self) -> str:
    """Generate HTML version of report for PDF rendering."""
    # Convert self.sections to HTML
    # Keep base64 image embedding
    # Return complete HTML document
```

### Step 1.5: Update Frontend (1-2 hours)

**Modify:** `app/templates/index.html`

**Add to report section:**
```html
<div class="form-group">
    <label>Report Format</label>
    <select id="report-format">
        <option value="markdown">Markdown</option>
        <option value="pdf">PDF</option>
        <option value="both">Both</option>
    </select>
</div>

<div class="flex">
    <button id="generate-report-btn">Generate Report</button>
    <button id="download-pdf-btn" class="btn-secondary hidden">Download PDF</button>
    <button id="download-md-btn" class="btn-secondary hidden">Download Markdown</button>
</div>
```

**JavaScript updates:**
```javascript
// Handle format selection and show appropriate download buttons
document.getElementById('generate-report-btn').addEventListener('click', async () => {
    const format = document.getElementById('report-format').value;
    // Fetch with format parameter
    // Show appropriate download buttons
});
```

### Step 1.6: Testing (1 hour)

**Test cases:**
- Empty report (no Q&As)
- Single Q&A report
- Large report (10+ Q&As with screenshots)
- Special characters in Markdown (code blocks, links, bold, etc.)
- Very long code screenshots (test page breaks)
- Different browsers downloading PDF

### Phase 1 Deliverable

Users can:
- Generate PDF reports alongside Markdown
- Choose format at generation time (MD / PDF / Both)
- Download professional PDFs with:
  - Proper page breaks
  - Headers/footers with page numbers
  - Embedded high-quality code screenshots
  - Consistent branding matching UI theme

---

## Phase 2: User Authentication & Database Persistence

**Timeline:** 9-10 days (~30-35 hours)
**Complexity:** High
**Risk:** Medium (major architectural change)

### Database Schema Design

#### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    is_superuser BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### Analysis Sessions Table
```sql
CREATE TABLE analysis_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id VARCHAR(36) UNIQUE NOT NULL,  -- UUID
    user_id INTEGER NULL,  -- NULL for demo mode
    repo_url VARCHAR(500) NOT NULL,
    workspace_path VARCHAR(500) NOT NULL,
    status VARCHAR(20) DEFAULT 'active',  -- active, completed, failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_sessions_user_id ON analysis_sessions(user_id);
CREATE INDEX idx_sessions_session_id ON analysis_sessions(session_id);
```

#### Q&A History Table
```sql
CREATE TABLE qa_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id VARCHAR(36) NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    code_blocks TEXT,  -- JSON array
    screenshot_paths TEXT,  -- JSON array
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES analysis_sessions(session_id) ON DELETE CASCADE
);

CREATE INDEX idx_qa_session_id ON qa_history(session_id);
```

#### Refresh Tokens Table
```sql
CREATE TABLE refresh_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    token VARCHAR(500) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
```

### Step 2.1: Database Infrastructure (Day 4-5, ~6 hours)

**Update `requirements.txt`:**
```txt
# NEW: Database & ORM
sqlalchemy==2.0.36
alembic==1.14.0
aiosqlite==0.20.0      # For async SQLite
asyncpg==0.30.0        # For future PostgreSQL migration

# NEW: Authentication
pyjwt==2.10.1
passlib[bcrypt]==1.7.4
python-multipart==0.0.12  # Already exists
```

**New file:** `app/database.py`
```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_db() -> AsyncSession:
    """Dependency for getting database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

**New file:** `app/models.py`
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    sessions = relationship("AnalysisSession", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")

class AnalysisSession(Base):
    __tablename__ = "analysis_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(36), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # NULL for demo
    repo_url = Column(String(500), nullable=False)
    workspace_path = Column(String(500), nullable=False)
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="sessions")
    qa_history = relationship("QAHistory", back_populates="session", cascade="all, delete-orphan")

class QAHistory(Base):
    __tablename__ = "qa_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("analysis_sessions.session_id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    code_blocks = Column(Text)  # JSON
    screenshot_paths = Column(Text)  # JSON
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    session = relationship("AnalysisSession", back_populates="qa_history")

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(500), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="refresh_tokens")
```

**Setup Alembic:**
```bash
alembic init alembic
```

**Configure `alembic/env.py`:**
```python
from app.database import Base
from app.models import User, AnalysisSession, QAHistory, RefreshToken

target_metadata = Base.metadata
```

**Create initial migration:**
```bash
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

**Update `app/config.py`:**
```python
class Settings:
    # Existing settings...

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./compliance.db"
    )

    # JWT Settings
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")  # MUST be set in production!
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Security
    BCRYPT_ROUNDS: int = 12
```

**Update `.env.example`:**
```env
# Existing settings...

# Database (SQLite for dev, PostgreSQL for prod)
DATABASE_URL=sqlite+aiosqlite:///./compliance.db
# DATABASE_URL=postgresql+asyncpg://user:pass@localhost/compliance

# JWT Security - CHANGE IN PRODUCTION!
SECRET_KEY=change-this-to-a-random-secret-key-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

### Step 2.2: Authentication Service (Day 6, ~4-5 hours)

**New file:** `app/services/auth_service.py`

```python
from datetime import datetime, timedelta
from typing import Optional
import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import User, RefreshToken
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt."""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against a hash."""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(user_id: int, username: str) -> str:
        """Create JWT access token (short-lived)."""
        expires = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        payload = {
            "sub": str(user_id),
            "username": username,
            "exp": expires,
            "type": "access"
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    @staticmethod
    def create_refresh_token(user_id: int) -> tuple[str, datetime]:
        """Create JWT refresh token (long-lived)."""
        expires = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        payload = {
            "sub": str(user_id),
            "exp": expires,
            "type": "refresh"
        }
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return token, expires

    @staticmethod
    def decode_token(token: str) -> dict:
        """Decode and validate JWT token."""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token")

    async def register_user(
        self,
        db: AsyncSession,
        username: str,
        email: str,
        password: str
    ) -> User:
        """Create new user account."""
        # Check if user exists
        stmt = select(User).where((User.username == username) | (User.email == email))
        result = await db.execute(stmt)
        if result.scalar_one_or_none():
            raise ValueError("Username or email already exists")

        # Create user
        user = User(
            username=username,
            email=email,
            hashed_password=self.hash_password(password),
            is_active=True
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def authenticate_user(
        self,
        db: AsyncSession,
        username: str,
        password: str
    ) -> Optional[User]:
        """Authenticate user and return user object if valid."""
        stmt = select(User).where(User.username == username)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user or not self.verify_password(password, user.hashed_password):
            return None

        if not user.is_active:
            return None

        return user

    async def save_refresh_token(
        self,
        db: AsyncSession,
        user_id: int,
        token: str,
        expires_at: datetime
    ):
        """Save refresh token to database."""
        refresh_token = RefreshToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at
        )
        db.add(refresh_token)
        await db.commit()

    async def revoke_refresh_token(self, db: AsyncSession, token: str):
        """Revoke (delete) refresh token."""
        stmt = select(RefreshToken).where(RefreshToken.token == token)
        result = await db.execute(stmt)
        refresh_token = result.scalar_one_or_none()

        if refresh_token:
            await db.delete(refresh_token)
            await db.commit()

auth_service = AuthService()
```

### Step 2.3: Auth Endpoints (Day 7, ~4-5 hours)

**New file:** `app/api/auth.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr
from app.database import get_db
from app.services.auth_service import auth_service
from app.models import User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    refresh_token: str

@router.post("/register", response_model=dict)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user account."""
    try:
        user = await auth_service.register_user(
            db,
            request.username,
            request.email,
            request.password
        )
        return {
            "message": "User created successfully",
            "user_id": user.id,
            "username": user.username
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """Login and get access + refresh tokens."""
    user = await auth_service.authenticate_user(db, request.username, request.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    # Create tokens
    access_token = auth_service.create_access_token(user.id, user.username)
    refresh_token, expires_at = auth_service.create_refresh_token(user.id)

    # Save refresh token
    await auth_service.save_refresh_token(db, user.id, refresh_token, expires_at)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )

@router.post("/refresh", response_model=dict)
async def refresh_token(
    request: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """Exchange refresh token for new access token."""
    try:
        payload = auth_service.decode_token(request.refresh_token)

        if payload.get("type") != "refresh":
            raise ValueError("Invalid token type")

        user_id = int(payload.get("sub"))

        # Get user
        user = await db.get(User, user_id)
        if not user or not user.is_active:
            raise ValueError("User not found or inactive")

        # Create new access token
        access_token = auth_service.create_access_token(user.id, user.username)

        return {
            "access_token": access_token,
            "token_type": "bearer"
        }

    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

@router.post("/logout")
async def logout(
    request: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """Logout by revoking refresh token."""
    await auth_service.revoke_refresh_token(db, request.refresh_token)
    return {"message": "Logged out successfully"}

@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    """Get current user information."""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at
    }
```

**New file:** `app/dependencies.py`

```python
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.auth_service import auth_service
from app.models import User

security = HTTPBearer(auto_error=False)  # auto_error=False for optional auth

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user from JWT token (optional)."""
    if not credentials:
        return None  # No token = demo mode

    try:
        payload = auth_service.decode_token(credentials.credentials)

        if payload.get("type") != "access":
            return None

        user_id = int(payload.get("sub"))
        user = await db.get(User, user_id)

        if not user:
            return None

        return user

    except (ValueError, KeyError):
        return None

async def get_current_active_user(
    current_user: Optional[User] = Depends(get_current_user)
) -> Optional[User]:
    """Get current active user (optional for demo mode)."""
    if current_user and not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

async def require_authenticated_user(
    current_user: Optional[User] = Depends(get_current_user)
) -> User:
    """Require authenticated user (no demo mode)."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
```

**Update `app/main.py`:**
```python
from app.api import auth  # NEW

app.include_router(auth.router)  # NEW
```

### Step 2.4: Demo Mode Support (Day 8, ~3-4 hours)

**Design Decisions:**
- Demo sessions: `user_id = NULL` in database
- Demo sessions deleted on server restart (ephemeral)
- Authenticated sessions: `user_id = <user_id>`, persisted
- UI shows banner: "Demo Mode - Sessions will be lost on restart. Login to save your work."

**Database behavior:**
- Demo sessions survive until server restart
- On startup, delete all sessions where `user_id IS NULL`
- Authenticated sessions persist across restarts

**Add to `app/main.py`:**
```python
from app.database import AsyncSessionLocal
from app.models import AnalysisSession

@app.on_event("startup")
async def cleanup_demo_sessions():
    """Delete demo sessions on startup."""
    async with AsyncSessionLocal() as db:
        # Delete demo sessions (user_id IS NULL)
        await db.execute(
            delete(AnalysisSession).where(AnalysisSession.user_id == None)
        )
        await db.commit()
```

### Step 2.5: Migrate Agent Service (Day 9, ~5-6 hours)

**Modify:** `app/services/agent_service.py`

**BEFORE (in-memory):**
```python
class AgentService:
    def __init__(self):
        self.sessions: dict[str, AnalysisSession] = {}
```

**AFTER (database):**
```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import AnalysisSession as DBSession, QAHistory
from typing import Optional

class AgentService:
    def __init__(self):
        # Remove in-memory dict
        pass

    async def create_session(
        self,
        repo_url: str,
        db: AsyncSession,
        user_id: Optional[int] = None  # NULL for demo mode
    ) -> str:
        """Create new analysis session in database."""
        session_id = str(uuid.uuid4())
        workspace_path = settings.WORKSPACE_DIR / (f"user_{user_id}" if user_id else "demo") / session_id
        workspace_path.mkdir(parents=True, exist_ok=True)

        # Save to database
        db_session = DBSession(
            session_id=session_id,
            user_id=user_id,
            repo_url=repo_url,
            workspace_path=str(workspace_path),
            status="active"
        )
        db.add(db_session)
        await db.commit()
        await db.refresh(db_session)

        return session_id

    async def get_session(
        self,
        session_id: str,
        db: AsyncSession,
        user_id: Optional[int] = None
    ) -> Optional[DBSession]:
        """Get session from database with ownership check."""
        stmt = select(DBSession).where(DBSession.session_id == session_id)
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()

        if not session:
            return None

        # Check ownership: demo users can only access demo sessions
        # Authenticated users can only access their own sessions
        if user_id is None:
            # Demo mode: can only access demo sessions
            if session.user_id is not None:
                return None
        else:
            # Authenticated: can only access own sessions
            if session.user_id != user_id:
                return None

        return session

    async def add_to_history(
        self,
        session_id: str,
        question: str,
        answer: str,
        code_blocks: list,
        screenshot_paths: list,
        db: AsyncSession
    ):
        """Add Q&A to session history in database."""
        import json

        qa = QAHistory(
            session_id=session_id,
            question=question,
            answer=answer,
            code_blocks=json.dumps(code_blocks) if code_blocks else None,
            screenshot_paths=json.dumps(screenshot_paths) if screenshot_paths else None
        )
        db.add(qa)
        await db.commit()

    async def get_session_history(
        self,
        session_id: str,
        db: AsyncSession
    ) -> list[QAHistory]:
        """Get all Q&A history for a session."""
        stmt = select(QAHistory).where(QAHistory.session_id == session_id).order_by(QAHistory.created_at)
        result = await db.execute(stmt)
        return result.scalars().all()
```

### Step 2.6: Update Endpoints (Day 10, ~4-5 hours)

**Modify all endpoint files** to support optional authentication and user isolation.

**Pattern for all endpoints:**
```python
from app.dependencies import get_current_active_user
from app.models import User

@router.post("/sessions")
async def create_session(
    request: CreateSessionRequest,
    db: AsyncSession = Depends(get_db),  # NEW
    current_user: Optional[User] = Depends(get_current_active_user)  # NEW: Optional!
):
    """Create session (demo or authenticated)."""
    user_id = current_user.id if current_user else None

    session_id = await agent_service.create_session(
        request.repo_url,
        db,
        user_id=user_id
    )

    return {
        "session_id": session_id,
        "mode": "authenticated" if current_user else "demo"
    }

@router.post("/analyze")
async def analyze_repository(
    request: AnalyzeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_active_user)
):
    """Analyze repository with ownership check."""
    user_id = current_user.id if current_user else None

    # Get session with ownership validation
    session = await agent_service.get_session(request.session_id, db, user_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # ... rest of analysis logic
```

**Files to update:**
- `app/api/repos.py` - All session operations
- `app/api/questions.py` - All Q&A operations
- `app/api/reports.py` - All report operations

**Key changes:**
1. Add `db: AsyncSession = Depends(get_db)` to all endpoints
2. Add `current_user: Optional[User] = Depends(get_current_active_user)`
3. Extract `user_id` from `current_user` (or None for demo)
4. Pass `user_id` to all service methods
5. Always validate session ownership before operations

### Step 2.7: Frontend Updates (Day 11, ~5-6 hours)

**Modify:** `app/templates/index.html`

**Add login/register UI:**
```html
<header>
    <div class="container">
        <div class="flex" style="justify-content: space-between; align-items: center;">
            <div>
                <h1>🔍 Code Repository Analyzer</h1>
                <p class="subtitle">Analyze repositories using Claude Agent SDK</p>
            </div>
            <div id="auth-section">
                <!-- Show when not logged in -->
                <div id="auth-buttons" class="flex">
                    <button id="login-btn" class="btn-secondary">Login</button>
                    <button id="register-btn" class="btn-secondary">Register</button>
                </div>

                <!-- Show when logged in -->
                <div id="user-info" class="hidden">
                    <span>Welcome, <strong id="username"></strong>!</span>
                    <button id="logout-btn" class="btn-secondary">Logout</button>
                </div>
            </div>
        </div>
    </div>
</header>

<!-- Demo mode banner -->
<div id="demo-banner" class="alert alert-warning hidden">
    ⚠️ Demo Mode: Your sessions will be lost when the server restarts.
    <a href="#" id="banner-login-link">Login</a> to save your work permanently.
</div>

<!-- Login Modal -->
<div id="login-modal" class="modal hidden">
    <div class="modal-content">
        <h2>Login</h2>
        <form id="login-form">
            <div class="form-group">
                <label>Username</label>
                <input type="text" id="login-username" required>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" id="login-password" required>
            </div>
            <div class="flex">
                <button type="submit">Login</button>
                <button type="button" id="cancel-login" class="btn-secondary">Cancel</button>
            </div>
        </form>
    </div>
</div>

<!-- Register Modal -->
<div id="register-modal" class="modal hidden">
    <div class="modal-content">
        <h2>Register</h2>
        <form id="register-form">
            <div class="form-group">
                <label>Username</label>
                <input type="text" id="register-username" required>
            </div>
            <div class="form-group">
                <label>Email</label>
                <input type="email" id="register-email" required>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" id="register-password" required>
            </div>
            <div class="flex">
                <button type="submit">Register</button>
                <button type="button" id="cancel-register" class="btn-secondary">Cancel</button>
            </div>
        </form>
    </div>
</div>
```

**Add JavaScript for auth:**
```javascript
// Token storage
let accessToken = localStorage.getItem('access_token');
let refreshToken = localStorage.getItem('refresh_token');

// Check if logged in on page load
if (accessToken) {
    fetchUserInfo();
} else {
    showDemoBanner();
}

// Helper to add auth header
function getHeaders() {
    const headers = {'Content-Type': 'application/json'};
    if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`;
    }
    return headers;
}

// Login
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });

        if (!response.ok) throw new Error('Login failed');

        const data = await response.json();
        accessToken = data.access_token;
        refreshToken = data.refresh_token;

        localStorage.setItem('access_token', accessToken);
        localStorage.setItem('refresh_token', refreshToken);

        document.getElementById('login-modal').classList.add('hidden');
        fetchUserInfo();
        hideDemoBanner();
    } catch (error) {
        alert('Login failed: ' + error.message);
    }
});

// Register
document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('register-username').value;
    const email = document.getElementById('register-email').value;
    const password = document.getElementById('register-password').value;

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, email, password})
        });

        if (!response.ok) throw new Error('Registration failed');

        alert('Registration successful! Please login.');
        document.getElementById('register-modal').classList.add('hidden');
        document.getElementById('login-modal').classList.remove('hidden');
    } catch (error) {
        alert('Registration failed: ' + error.message);
    }
});

// Logout
document.getElementById('logout-btn').addEventListener('click', async () => {
    try {
        await fetch('/api/auth/logout', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({refresh_token: refreshToken})
        });
    } catch (error) {
        console.error('Logout error:', error);
    }

    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    accessToken = null;
    refreshToken = null;

    document.getElementById('auth-buttons').classList.remove('hidden');
    document.getElementById('user-info').classList.add('hidden');
    showDemoBanner();
});

// Fetch user info
async function fetchUserInfo() {
    try {
        const response = await fetch('/api/auth/me', {
            headers: getHeaders()
        });

        if (!response.ok) throw new Error('Failed to fetch user');

        const user = await response.json();
        document.getElementById('username').textContent = user.username;
        document.getElementById('auth-buttons').classList.add('hidden');
        document.getElementById('user-info').classList.remove('hidden');
    } catch (error) {
        console.error('Failed to fetch user info:', error);
        // Invalid token, clear storage
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        accessToken = null;
        refreshToken = null;
    }
}

// Update all API calls to use getHeaders()
// Example:
const response = await fetch('/api/repos/sessions', {
    method: 'POST',
    headers: getHeaders(),  // NEW: Include auth header if available
    body: JSON.stringify({repo_url: repoUrl})
});
```

**Add CSS for modals:**
```css
.modal {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.7);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 1000;
}

.modal.hidden {
    display: none;
}

.modal-content {
    background: white;
    padding: 2rem;
    border-radius: 8px;
    max-width: 400px;
    width: 90%;
}
```

### Step 2.8: Testing & Documentation (Day 12, ~3-4 hours)

**Test Cases:**

1. **Demo Mode**
   - Create session without login
   - Ask questions
   - Generate report
   - Restart server → sessions lost
   - Verify demo user cannot access authenticated sessions

2. **Authenticated Mode**
   - Register new account
   - Login
   - Create session
   - Ask questions
   - Generate report
   - Restart server → sessions persist
   - Logout and login again → sessions still there

3. **User Isolation**
   - User A creates session
   - User B tries to access User A's session → 404
   - User A can access own session → Success

4. **Token Management**
   - Access token expires after 15 minutes → auto-refresh
   - Invalid token → redirect to login
   - Logout → token revoked

5. **Edge Cases**
   - Very long sessions (100+ Q&As)
   - Concurrent sessions from same user
   - Database connection failures

**Update README.md:**
```markdown
## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
playwright install
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env and set:
# - ANTHROPIC_API_KEY
# - SECRET_KEY (generate with: openssl rand -hex 32)
```

### 3. Initialize Database
```bash
alembic upgrade head
```

### 4. Run Application
```bash
python run.py
```

## Features

- **Demo Mode**: Try the app without creating an account (sessions are temporary)
- **User Accounts**: Register to save sessions permanently
- **PDF Export**: Download reports as professional PDFs
- **Code Screenshots**: Syntax-highlighted code images embedded in reports

## API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.
```

### Phase 2 Deliverable

Users can:
- **Demo Mode**: Try app without registration (ephemeral sessions)
- **Register/Login**: Create account for persistent sessions
- **User Isolation**: Each user only sees their own sessions
- **Token Auth**: Secure JWT-based authentication
- **Database Persistence**: Sessions survive server restarts
- **Future-Ready**: Easy migration to PostgreSQL when needed

---

## PostgreSQL Migration Path (Future)

When ready to scale to PostgreSQL:

### Step 1: Install PostgreSQL
```bash
# macOS
brew install postgresql@16
brew services start postgresql@16

# Ubuntu
sudo apt install postgresql-16
```

### Step 2: Create Database
```bash
createdb compliance
```

### Step 3: Update Environment
```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost/compliance
```

### Step 4: Run Migrations
```bash
alembic upgrade head
```

### Step 5: Optional - Migrate Data from SQLite
```bash
# Install pgloader
brew install pgloader  # macOS

# Migrate data
pgloader compliance.db postgresql://user:password@localhost/compliance
```

**No code changes required!** SQLAlchemy handles the database differences.

---

## Summary Timeline

| Phase | Feature | Days | Hours |
|-------|---------|------|-------|
| **Phase 1** | PDF Export | 2-3 | 8-10 |
| **Phase 2.1** | Database Setup | 2 | 6 |
| **Phase 2.2** | Auth Service | 1 | 4-5 |
| **Phase 2.3** | Auth Endpoints | 1 | 4-5 |
| **Phase 2.4** | Demo Mode | 1 | 3-4 |
| **Phase 2.5** | Migrate Storage | 1 | 5-6 |
| **Phase 2.6** | Update Endpoints | 1 | 4-5 |
| **Phase 2.7** | Frontend | 1 | 5-6 |
| **Phase 2.8** | Testing & Docs | 1 | 3-4 |
| **TOTAL** | Both Features | **12-13** | **42-50** |

---

## Risk Assessment

### Phase 1 Risks (Low)
- **PDF rendering issues**: WeasyPrint is mature and well-tested
- **Image quality**: Base64 embedding works well, tested approach
- **Mitigation**: Test with various report sizes early

### Phase 2 Risks (Medium)
- **Database migration complexity**: Using SQLAlchemy reduces risk
- **Auth security**: Following FastAPI best practices
- **Session isolation bugs**: Thorough testing required
- **Token expiration handling**: Need robust refresh logic
- **Mitigation**: Comprehensive test suite, staged rollout

---

## Success Metrics

### Phase 1 (PDF)
- PDF generation time < 5 seconds
- PDF file size < 10MB for typical reports
- 100% image preservation
- All Markdown formatting preserved

### Phase 2 (Auth)
- Login/register response < 200ms
- Token refresh seamless (< 100ms)
- Zero cross-user data leaks
- 99.9% database uptime
- Session queries < 50ms

---

## Questions & Next Steps

### Before Starting
1. Review plan and confirm approach
2. Set up development environment
3. Create SECRET_KEY for JWT
4. Install all dependencies

### During Development
1. Start with Phase 1 (PDF) - quick win
2. Test thoroughly before moving to Phase 2
3. Deploy Phase 1 to production first
4. Then tackle Phase 2 in stages

### After Completion
1. Monitor performance metrics
2. Gather user feedback
3. Plan PostgreSQL migration when needed
4. Consider additional features:
   - Team/organization support
   - Role-based access control
   - Session sharing
   - Export history

---

**Ready to implement?** Start with Phase 1 for a quick win with PDF export!