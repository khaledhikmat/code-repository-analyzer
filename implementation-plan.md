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

## Phase 3: Gemini Model SDK Integration

**Timeline:** 5-6 days (~18-22 hours)
**Complexity:** Medium-High
**Risk:** Medium (new AI provider integration)

### Overview

Add support for Google's Gemini API alongside Claude Agent SDK, allowing users to choose their AI provider via `.env` configuration. Provider is auto-detected based on which API key is present.

### Why Add Gemini?

- **Cost Savings**: 40-60% cheaper than Claude (Gemini 2.5 Flash vs Claude Sonnet)
- **Free Tier**: Gemini 2.5 Flash offers free tier for development/testing
- **User Choice**: Flexibility to use preferred model or switch based on budget
- **Performance**: Faster iteration speed for some code analysis tasks
- **Future-Proof**: Multi-provider support reduces vendor lock-in

### Key Research Findings

#### Gemini SDK Information
- **Package**: `google-genai>=1.0.0` (GA release, not experimental)
- **Import**: `from google import genai`
- **Capabilities**: Function calling with automatic execution, multi-turn conversations
- **Models**: Gemini 2.5 Flash (default), Gemini 2.5 Pro, Gemini 3.1 Pro

#### Critical Differences from Claude Agent SDK

| Feature | Claude Agent SDK | Gemini API |
|---------|-----------------|------------|
| **Built-in grep** | ✅ Yes | ❌ No - must implement |
| **Built-in file read** | ✅ Yes | ❌ No - must implement |
| **Built-in bash** | ✅ Yes | ❌ No - must implement |
| **Built-in glob** | ✅ Yes | ❌ No - must implement |
| **Auto-execution** | ✅ Yes (all tools) | ✅ Yes (Python functions) |
| **Async generators** | ✅ Yes (complex) | ❌ No (simpler sync API) |
| **Pricing** | $3/M input tokens | $0.00/M (free tier) or $1.25/M (Pro) |

**Key Insight**: Gemini requires custom tool implementation (grep, read, bash, glob) but has simpler async handling (no async generators).

### Step 3.1: Add Dependencies (30 minutes)

**Update `requirements.txt`:**
```txt
# Existing dependencies...

# NEW: Gemini Model SDK
google-genai>=1.0.0
```

**Installation:**
```bash
pip install google-genai
```

### Step 3.2: Environment Configuration (1 hour)

**Update `.env.example`:**
```env
# Existing settings...

# AI Provider Configuration
# Provide ANTHROPIC_API_KEY for Claude, GEMINI_API_KEY for Gemini, or both
ANTHROPIC_API_KEY=your_anthropic_key_here
GEMINI_API_KEY=your_gemini_key_here

# Optional: Force specific provider (auto-detected if not set)
# MODEL_PROVIDER=claude  # or "gemini"
# If both keys present and MODEL_PROVIDER not set, defaults to Claude

# Gemini Model Selection (default: gemini-2.5-flash)
# GEMINI_MODEL=gemini-2.5-flash  # Free tier, fast, cost-effective
# GEMINI_MODEL=gemini-2.5-pro    # Higher quality, 1M context, $1.25/M input
```

**Update `app/config.py`:**
```python
class Settings:
    # Existing settings...

    # AI Provider Settings
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    MODEL_PROVIDER: str = os.getenv("MODEL_PROVIDER", "")  # "claude" | "gemini" | ""

    # Gemini Settings
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    def get_active_provider(self) -> str:
        """Auto-detect provider based on API keys."""
        if self.MODEL_PROVIDER:
            return self.MODEL_PROVIDER

        # Auto-detect: default to Claude if both present
        if self.ANTHROPIC_API_KEY:
            return "claude"
        elif self.GEMINI_API_KEY:
            return "gemini"
        else:
            raise ValueError("No AI provider API key configured")
```

### Step 3.3: Implement Custom Tools for Gemini (3-4 hours)

**New directory:** `app/services/tools/`

**File:** `app/services/tools/__init__.py`
```python
"""Custom tools for Gemini function calling."""
```

**File:** `app/services/tools/grep_tool.py`
```python
import subprocess
from pathlib import Path
from typing import Optional

def grep_search(
    pattern: str,
    directory: str = ".",
    file_pattern: str = "*",
    max_results: int = 100
) -> str:
    """Search for regex pattern in files.

    Args:
        pattern: Regular expression to search for
        directory: Directory to search in (relative to workspace)
        file_pattern: Glob pattern for files (e.g., "*.py", "*.js")
        max_results: Maximum number of results to return

    Returns:
        Search results with file paths and line numbers
    """
    try:
        result = subprocess.run(
            [
                'grep',
                '-r',           # Recursive
                '-n',           # Show line numbers
                '-H',           # Show file names
                '--include', file_pattern,
                pattern,
                directory
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > max_results:
                return '\n'.join(lines[:max_results]) + f'\n\n... ({len(lines) - max_results} more results)'
            return result.stdout
        elif result.returncode == 1:
            return "No matches found"
        else:
            return f"Error: {result.stderr}"

    except subprocess.TimeoutExpired:
        return "Error: Search timed out (>30s)"
    except Exception as e:
        return f"Error: {str(e)}"
```

**File:** `app/services/tools/read_tool.py`
```python
from pathlib import Path
from typing import Optional

def read_file(file_path: str, max_lines: Optional[int] = None) -> str:
    """Read contents of a file.

    Args:
        file_path: Path to file (relative to workspace)
        max_lines: Optional limit on number of lines to read

    Returns:
        File contents as string
    """
    try:
        path = Path(file_path)

        if not path.exists():
            return f"Error: File not found: {file_path}"

        if not path.is_file():
            return f"Error: Not a file: {file_path}"

        content = path.read_text(encoding='utf-8')

        if max_lines:
            lines = content.split('\n')
            if len(lines) > max_lines:
                return '\n'.join(lines[:max_lines]) + f'\n\n... ({len(lines) - max_lines} more lines)'

        return content

    except UnicodeDecodeError:
        return f"Error: Cannot read file (binary or unsupported encoding): {file_path}"
    except Exception as e:
        return f"Error reading file: {str(e)}"
```

**File:** `app/services/tools/bash_tool.py`
```python
import subprocess
from typing import Optional

def run_bash(command: str, timeout: int = 30) -> str:
    """Execute bash command in workspace.

    Args:
        command: Bash command to execute
        timeout: Command timeout in seconds (default: 30)

    Returns:
        Command output (stdout + stderr)
    """
    try:
        # Security: Warn about potentially dangerous commands
        dangerous_patterns = ['rm -rf /', 'dd if=', 'mkfs', ':(){:|:&};:']
        if any(pattern in command for pattern in dangerous_patterns):
            return f"Error: Command blocked for safety: {command}"

        result = subprocess.run(
            ['bash', '-c', command],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += "\n[stderr]\n" + result.stderr

        return output if output else "Command completed with no output"

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out (>{timeout}s)"
    except Exception as e:
        return f"Error executing command: {str(e)}"
```

**File:** `app/services/tools/glob_tool.py`
```python
from pathlib import Path
from typing import List

def glob_search(pattern: str, directory: str = ".") -> str:
    """Search for files matching glob pattern.

    Args:
        pattern: Glob pattern (e.g., "**/*.py", "src/**/*.js")
        directory: Directory to search in

    Returns:
        Newline-separated list of matching file paths
    """
    try:
        dir_path = Path(directory)

        if not dir_path.exists():
            return f"Error: Directory not found: {directory}"

        matches = list(dir_path.glob(pattern))

        if not matches:
            return f"No files found matching pattern: {pattern}"

        # Sort by modification time (most recent first)
        matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        # Limit to 500 results
        if len(matches) > 500:
            results = '\n'.join(str(p) for p in matches[:500])
            return results + f'\n\n... ({len(matches) - 500} more files)'

        return '\n'.join(str(p) for p in matches)

    except Exception as e:
        return f"Error: {str(e)}"
```

### Step 3.4: Create Gemini Agent Service (4-5 hours)

**New file:** `app/services/gemini_agent_service.py`

```python
from google import genai
from google.genai import types
from pathlib import Path
from typing import List, Optional
import os
import asyncio
from app.config import settings
from app.services.tools.grep_tool import grep_search
from app.services.tools.read_tool import read_file
from app.services.tools.bash_tool import run_bash
from app.services.tools.glob_tool import glob_search

class GeminiAgentService:
    """Service for Gemini API with custom code analysis tools."""

    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.model = settings.GEMINI_MODEL

    def _create_tools(self, workspace_path: str) -> List:
        """Create custom tools bound to workspace path.

        Tools are Python functions that Gemini can call automatically.
        """
        workspace = Path(workspace_path)

        # Create closures with workspace context
        def _grep(pattern: str, directory: str = ".", file_pattern: str = "*") -> str:
            full_dir = workspace / directory
            return grep_search(pattern, str(full_dir), file_pattern)

        def _read(file_path: str, max_lines: Optional[int] = None) -> str:
            full_path = workspace / file_path
            return read_file(str(full_path), max_lines)

        def _bash(command: str) -> str:
            # Execute in workspace directory
            original_cwd = os.getcwd()
            try:
                os.chdir(workspace)
                return run_bash(command)
            finally:
                os.chdir(original_cwd)

        def _glob(pattern: str, directory: str = ".") -> str:
            full_dir = workspace / directory
            return glob_search(pattern, str(full_dir))

        # Assign proper names for Gemini to understand
        _grep.__name__ = "grep_search"
        _read.__name__ = "read_file"
        _bash.__name__ = "run_bash"
        _glob.__name__ = "glob_search"

        return [_grep, _read, _bash, _glob]

    def _run_query_sync(self, prompt: str, workspace_path: str) -> dict:
        """Run Gemini query with automatic function calling.

        Simpler than Claude SDK - no async generators!
        """
        tools = self._create_tools(workspace_path)

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=tools,
                    automatic_function_calling=types.AutomaticFunctionCallingConfig()
                )
            )

            # Extract text response
            text_response = response.text if hasattr(response, 'text') else ""

            return {
                "answer": text_response,
                "provider": "gemini",
                "model": self.model
            }

        except Exception as e:
            return {
                "answer": f"Error from Gemini: {str(e)}",
                "provider": "gemini",
                "model": self.model,
                "error": True
            }

    async def ask_question(self, question: str, workspace_path: str) -> dict:
        """Async wrapper for asking questions about code.

        Uses thread isolation for consistency with Claude SDK.
        """
        return await asyncio.to_thread(
            self._run_query_sync,
            question,
            workspace_path
        )

    async def analyze_repository(self, workspace_path: str) -> str:
        """Analyze repository structure and provide summary."""
        analysis_prompt = f"""
        Analyze the codebase in the current directory. Provide:
        1. Project type (language, framework)
        2. Directory structure overview
        3. Main entry points
        4. Key dependencies
        5. Architecture patterns

        Use the available tools (grep_search, read_file, run_bash, glob_search) to explore the codebase.
        """

        result = await self.ask_question(analysis_prompt, workspace_path)
        return result.get("answer", "Analysis failed")
```

### Step 3.5: Create Agent Factory (2 hours)

**New file:** `app/services/agent_factory.py`

```python
from typing import Union
from app.config import settings
from app.services.agent_service import AgentService
from app.services.gemini_agent_service import GeminiAgentService

def get_agent_service() -> Union[AgentService, GeminiAgentService]:
    """Factory to create appropriate agent service based on configuration.

    Auto-detects provider from API keys if MODEL_PROVIDER not set.
    Defaults to Claude if both keys present.
    """
    provider = settings.get_active_provider()

    if provider == "claude":
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY not configured")
        return AgentService()

    elif provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        return GeminiAgentService(api_key=settings.GEMINI_API_KEY)

    else:
        raise ValueError(f"Unknown provider: {provider}")

def get_provider_info() -> dict:
    """Get information about active AI provider."""
    try:
        provider = settings.get_active_provider()

        info = {
            "provider": provider,
            "available_providers": []
        }

        if settings.ANTHROPIC_API_KEY:
            info["available_providers"].append("claude")
        if settings.GEMINI_API_KEY:
            info["available_providers"].append("gemini")

        if provider == "gemini":
            info["model"] = settings.GEMINI_MODEL

        return info

    except ValueError as e:
        return {
            "provider": None,
            "error": str(e),
            "available_providers": []
        }
```

### Step 3.6: Update Existing Services (2-3 hours)

**Modify:** `app/services/agent_service.py`

Add provider info to session creation and responses:

```python
from app.services.agent_factory import get_provider_info

# In create_session method, add:
provider_info = get_provider_info()
# Store provider info in session metadata

# In ask_question method, add provider to response:
return {
    "answer": full_response,
    "provider": "claude",
    "model": "claude-agent-sdk"
}
```

### Step 3.7: Update API Endpoints (2 hours)

**Modify:** `app/api/repos.py`

```python
from app.services.agent_factory import get_agent_service, get_provider_info

# Update create_session endpoint
@router.post("/sessions")
async def create_session(request: CreateSessionRequest):
    """Create new analysis session using active provider."""
    try:
        agent_service = get_agent_service()
        provider_info = get_provider_info()

        # ... existing session creation logic ...

        return {
            "session_id": session_id,
            "provider": provider_info
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# Add new endpoint for provider info
@router.get("/provider-info")
async def get_active_provider():
    """Get information about active AI provider."""
    return get_provider_info()
```

**Modify:** `app/api/questions.py`

```python
from app.services.agent_factory import get_agent_service

@router.post("/ask")
async def ask_question(request: QuestionRequest):
    """Ask question using active provider."""
    agent_service = get_agent_service()

    # Rest of existing logic...
    # Response format stays the same (both providers return same structure)
```

### Step 3.8: Update Frontend (1-2 hours)

**Modify:** `app/templates/index.html`

Add provider indicator in UI:

```html
<!-- Add after repository URL input -->
<div id="provider-info" class="info-banner hidden">
    <span id="provider-text"></span>
</div>

<script>
// Fetch and display provider info on page load
async function loadProviderInfo() {
    try {
        const response = await fetch('/api/repos/provider-info');
        const info = await response.json();

        if (info.provider) {
            const providerText = document.getElementById('provider-text');
            providerText.textContent = `Using ${info.provider.toUpperCase()} for analysis`;

            if (info.model) {
                providerText.textContent += ` (${info.model})`;
            }

            document.getElementById('provider-info').classList.remove('hidden');
        }
    } catch (error) {
        console.error('Failed to load provider info:', error);
    }
}

// Call on page load
loadProviderInfo();
</script>
```

**Add CSS:**
```css
.info-banner {
    background-color: #e3f2fd;
    padding: 0.75rem 1rem;
    border-radius: 6px;
    margin-bottom: 1rem;
    font-size: 0.9rem;
    color: #1976d2;
}
```

### Step 3.9: Testing (2-3 hours)

**Test Cases:**

1. **Claude Only Configuration**
   - Set only `ANTHROPIC_API_KEY`
   - Verify uses Claude Agent SDK
   - Verify analysis quality

2. **Gemini Only Configuration**
   - Set only `GEMINI_API_KEY`
   - Verify uses Gemini API
   - Verify custom tools work (grep, read, bash, glob)
   - Verify analysis quality

3. **Both Keys Present**
   - Set both API keys
   - Verify defaults to Claude
   - Set `MODEL_PROVIDER=gemini` and verify switch

4. **Tool Functionality**
   - Test grep_search with various patterns
   - Test read_file with large files
   - Test run_bash with safe commands
   - Test glob_search with complex patterns

5. **Feature Parity**
   - Ask same questions to both providers
   - Compare response quality
   - Verify screenshots work with both
   - Verify reports work with both

6. **Error Handling**
   - No API keys configured
   - Invalid API key
   - Provider-specific errors

### Step 3.10: Documentation (1 hour)

**Update README.md:**

```markdown
## AI Provider Support

This application supports two AI providers:

### Claude Agent SDK (Default)
- **Setup**: Set `ANTHROPIC_API_KEY` in `.env`
- **Features**: Built-in code analysis tools, autonomous search
- **Pricing**: $3/M input tokens (Sonnet), $1/M (Haiku)

### Google Gemini API
- **Setup**: Set `GEMINI_API_KEY` in `.env`
- **Features**: Custom tool implementation, automatic function calling
- **Pricing**: FREE tier (Gemini 2.5 Flash) or $1.25/M input tokens (Pro)
- **Models**: `gemini-2.5-flash` (default), `gemini-2.5-pro`

### Provider Selection

The active provider is auto-detected based on which API key is configured:
- If only `ANTHROPIC_API_KEY` → Uses Claude
- If only `GEMINI_API_KEY` → Uses Gemini
- If both → Uses Claude (default)
- To force Gemini when both present: Set `MODEL_PROVIDER=gemini`

### Cost Comparison

| Provider | Model | Input Cost | Output Cost | Free Tier |
|----------|-------|------------|-------------|-----------|
| Claude | Sonnet 4.6 | $3/M | $15/M | No |
| Claude | Haiku 4.5 | $1/M | $5/M | No |
| Gemini | 2.5 Flash | $0/M | $0/M | Yes ✅ |
| Gemini | 2.5 Pro | $1.25/M | $10/M | Limited |

**Recommendation**: Use Gemini 2.5 Flash for development and cost-sensitive production use. Use Claude for highest quality analysis.
```

**Update CLAUDE.md:**

```markdown
## AI Provider Architecture

### Multi-Provider Support (Phase 3)

The app now supports both Claude Agent SDK and Gemini API:

**Provider Factory Pattern** (`app/services/agent_factory.py`):
- Auto-detects provider from `.env` configuration
- Returns appropriate service implementation
- Transparent to API endpoints (same interface)

**Claude Agent SDK** (`app/services/agent_service.py`):
- Built-in tools (grep, bash, read, glob)
- Async generator pattern (requires event loop isolation)
- Original implementation

**Gemini Agent Service** (`app/services/gemini_agent_service.py`):
- Custom tool implementation (`app/services/tools/`)
- Automatic function calling (simpler than Claude)
- No async generators (simpler context management)

**Tool Implementation** (`app/services/tools/`):
- `grep_tool.py` - Regex search in files
- `read_tool.py` - File reading with encoding handling
- `bash_tool.py` - Safe bash execution with timeouts
- `glob_tool.py` - File pattern matching

### Configuration

Set in `.env`:
```env
# Provide one or both API keys
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...

# Optional: Force specific provider
MODEL_PROVIDER=gemini  # or "claude"

# Optional: Choose Gemini model
GEMINI_MODEL=gemini-2.5-flash  # or "gemini-2.5-pro"
```

### Feature Parity

Both providers support:
- ✅ Code repository analysis
- ✅ Question answering
- ✅ Screenshot generation (provider-agnostic)
- ✅ Report generation (provider-agnostic)

Provider-specific differences:
- Claude: Built-in tools, deeper structural analysis
- Gemini: Custom tools, faster iteration, lower cost
```

### Phase 3 Deliverable

Users can:
- **Choose AI Provider**: Set API key for Claude, Gemini, or both
- **Auto-Detection**: Automatic provider selection from configuration
- **Cost Optimization**: Use free Gemini tier or switch based on budget
- **Same Features**: All functionality works with both providers
- **Transparent**: Provider choice doesn't affect UI or report format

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
| **Phase 3** | Gemini Integration | 5-6 | 18-22 |
| **TOTAL** | All Features | **17-19** | **60-72** |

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