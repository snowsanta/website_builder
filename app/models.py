from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class BlockType(str, Enum):
    HEADING = 'HEADING'
    TEXT = 'TEXT'
    IMAGE = 'IMAGE'
    BUTTON = 'BUTTON'
    DIVIDER = 'DIVIDER'

class HeadingProperties(BaseModel):
    text: str
    level: int = Field(default=1, ge=1, le=6)
    alignment: str = Field(default='left', pattern='^(left|center|right)$')

class TextProperties(BaseModel):
    content: str
    color: Optional[str] = None

class ImageProperties(BaseModel):
    src: str
    alt: str
    caption: Optional[str] = None

class ButtonProperties(BaseModel):
    label: str
    target_page_slug: str
    style: str = Field(default='primary', pattern='^(primary|secondary|outline)$')

class DividerProperties(BaseModel):
    thickness: str = Field(default='thin', pattern='^(thin|medium|thick)$')
    style: str = Field(default='solid', pattern='^(solid|dashed|dotted)$')

class Block(BaseModel):
    id: str
    page_id: str
    type: BlockType
    order: int  # 0-indexed sequential order
    properties: Dict[str, Any]

class Page(BaseModel):
    id: str
    site_id: str
    title: str
    slug: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Site(BaseModel):
    id: str
    title: str
    slug: str
    is_published: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class JobStatus(str, Enum):
    QUEUED = 'queued'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'

class PublishJob(BaseModel):
    id: str
    site_id: str
    status: JobStatus
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

class JsonDatabaseSchema(BaseModel):
    sites: List[Site] = []
    pages: List[Page] = []
    blocks: List[Block] = []
    publish_jobs: List[PublishJob] = []
