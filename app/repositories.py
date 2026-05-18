import uuid
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime
from app.models import Site, Page, Block, PublishJob, BlockType, JobStatus
from app.database import IJsonDatabaseService

class ISiteRepository(ABC):
    @abstractmethod
    async def find_by_id(self, site_id: str) -> Optional[Site]:
        pass

    @abstractmethod
    async def find_by_slug(self, slug: str) -> Optional[Site]:
        pass

    @abstractmethod
    async def find_all(self, query: Optional[str] = None) -> List[Site]:
        pass

    @abstractmethod
    async def create(self, title: str, slug: str) -> Site:
        pass

    @abstractmethod
    async def mark_as_published(self, site_id: str) -> Site:
        pass

    @abstractmethod
    async def delete(self, site_id: str) -> bool:
        pass

class IPageRepository(ABC):
    @abstractmethod
    async def find_by_id(self, page_id: str) -> Optional[Page]:
        pass

    @abstractmethod
    async def find_by_site_id(self, site_id: str) -> List[Page]:
        pass

    @abstractmethod
    async def find_by_slug(self, site_id: str, slug: str) -> Optional[Page]:
        pass

    @abstractmethod
    async def create(self, site_id: str, title: str, slug: str) -> Page:
        pass

    @abstractmethod
    async def delete(self, page_id: str) -> bool:
        pass

class IBlockRepository(ABC):
    @abstractmethod
    async def find_by_id(self, block_id: str) -> Optional[Block]:
        pass

    @abstractmethod
    async def find_by_page_id(self, page_id: str) -> List[Block]:
        pass

    @abstractmethod
    async def create(self, page_id: str, block_type: BlockType, order: int, properties: Dict[str, Any]) -> Block:
        pass

    @abstractmethod
    async def update_properties(self, block_id: str, properties: Dict[str, Any]) -> Block:
        pass

    @abstractmethod
    async def update_order(self, block_id: str, order: int) -> Block:
        pass

    @abstractmethod
    async def delete(self, block_id: str) -> bool:
        pass

    @abstractmethod
    async def search_blocks(self, query: str, block_type: Optional[BlockType] = None) -> List[Block]:
        pass

class IJobRepository(ABC):
    @abstractmethod
    async def create(self, site_id: str) -> PublishJob:
        pass

    @abstractmethod
    async def update_status(self, job_id: str, status: JobStatus, error_message: Optional[str] = None) -> PublishJob:
        pass

    @abstractmethod
    async def find_by_id(self, job_id: str) -> Optional[PublishJob]:
        pass

    @abstractmethod
    async def find_latest_by_site_id(self, site_id: str) -> Optional[PublishJob]:
        pass

    @abstractmethod
    async def find_next_queued(self) -> Optional[PublishJob]:
        pass


# --- Concrete Implementations backed by JSON database ---

class SiteRepository(ISiteRepository):
    def __init__(self, db: IJsonDatabaseService):
        self.db = db

    async def find_by_id(self, site_id: str) -> Optional[Site]:
        schema = await self.db.read()
        for site in schema.sites:
            if site.id == site_id:
                return site
        return None

    async def find_by_slug(self, slug: str) -> Optional[Site]:
        schema = await self.db.read()
        for site in schema.sites:
            if site.slug == slug:
                return site
        return None

    async def find_all(self, query: Optional[str] = None) -> List[Site]:
        schema = await self.db.read()
        if not query:
            return schema.sites
        query_lower = query.lower()
        return [s for s in schema.sites if query_lower in s.title.lower() or query_lower in s.slug.lower()]

    async def create(self, title: str, slug: str) -> Site:
        schema = await self.db.read()
        new_site = Site(
            id=f"site_{uuid.uuid4().hex[:8]}",
            title=title,
            slug=slug,
            is_published=False
        )
        schema.sites.append(new_site)
        await self.db.write(schema)
        return new_site

    async def mark_as_published(self, site_id: str) -> Site:
        schema = await self.db.read()
        for site in schema.sites:
            if site.id == site_id:
                site.is_published = True
                site.updated_at = datetime.utcnow()
                await self.db.write(schema)
                return site
        raise ValueError(f"Site {site_id} not found")

    async def delete(self, site_id: str) -> bool:
        schema = await self.db.read()
        original_len = len(schema.sites)
        schema.sites = [s for s in schema.sites if s.id != site_id]
        if len(schema.sites) < original_len:
            # Cascade delete associated pages and blocks
            pages_to_delete = [p.id for p in schema.pages if p.site_id == site_id]
            schema.pages = [p for p in schema.pages if p.site_id != site_id]
            schema.blocks = [b for b in schema.blocks if b.page_id not in pages_to_delete]
            schema.publish_jobs = [j for j in schema.publish_jobs if j.site_id != site_id]
            await self.db.write(schema)
            return True
        return False

class PageRepository(IPageRepository):
    def __init__(self, db: IJsonDatabaseService):
        self.db = db

    async def find_by_id(self, page_id: str) -> Optional[Page]:
        schema = await self.db.read()
        for page in schema.pages:
            if page.id == page_id:
                return page
        return None

    async def find_by_site_id(self, site_id: str) -> List[Page]:
        schema = await self.db.read()
        return [p for p in schema.pages if p.site_id == site_id]

    async def find_by_slug(self, site_id: str, slug: str) -> Optional[Page]:
        schema = await self.db.read()
        for page in schema.pages:
            if page.site_id == site_id and page.slug == slug:
                return page
        return None

    async def create(self, site_id: str, title: str, slug: str) -> Page:
        schema = await self.db.read()
        new_page = Page(
            id=f"page_{uuid.uuid4().hex[:8]}",
            site_id=site_id,
            title=title,
            slug=slug
        )
        schema.pages.append(new_page)
        await self.db.write(schema)
        return new_page

    async def delete(self, page_id: str) -> bool:
        schema = await self.db.read()
        original_len = len(schema.pages)
        schema.pages = [p for p in schema.pages if p.id != page_id]
        if len(schema.pages) < original_len:
            # Cascade delete blocks
            schema.blocks = [b for b in schema.blocks if b.page_id != page_id]
            await self.db.write(schema)
            return True
        return False

class BlockRepository(IBlockRepository):
    def __init__(self, db: IJsonDatabaseService):
        self.db = db

    async def find_by_id(self, block_id: str) -> Optional[Block]:
        schema = await self.db.read()
        for block in schema.blocks:
            if block.id == block_id:
                return block
        return None

    async def find_by_page_id(self, page_id: str) -> List[Block]:
        schema = await self.db.read()
        return [b for b in schema.blocks if b.page_id == page_id]

    async def create(self, page_id: str, block_type: BlockType, order: int, properties: Dict[str, Any]) -> Block:
        schema = await self.db.read()
        new_block = Block(
            id=f"block_{uuid.uuid4().hex[:8]}",
            page_id=page_id,
            type=block_type,
            order=order,
            properties=properties
        )
        schema.blocks.append(new_block)
        await self.db.write(schema)
        return new_block

    async def update_properties(self, block_id: str, properties: Dict[str, Any]) -> Block:
        schema = await self.db.read()
        for block in schema.blocks:
            if block.id == block_id:
                # Update properties matching target
                block.properties.update(properties)
                await self.db.write(schema)
                return block
        raise ValueError(f"Block {block_id} not found")

    async def update_order(self, block_id: str, order: int) -> Block:
        schema = await self.db.read()
        for block in schema.blocks:
            if block.id == block_id:
                block.order = order
                await self.db.write(schema)
                return block
        raise ValueError(f"Block {block_id} not found")

    async def delete(self, block_id: str) -> bool:
        schema = await self.db.read()
        original_len = len(schema.blocks)
        schema.blocks = [b for b in schema.blocks if b.id != block_id]
        if len(schema.blocks) < original_len:
            await self.db.write(schema)
            return True
        return False

    async def search_blocks(self, query: str, block_type: Optional[BlockType] = None) -> List[Block]:
        schema = await self.db.read()
        matched_blocks = []
        query_lower = query.lower()

        for block in schema.blocks:
            if block_type and block.type != block_type:
                continue
            
            # Inspect string properties based on block type
            match = False
            props = block.properties
            if block.type == BlockType.HEADING and "text" in props:
                match = query_lower in str(props["text"]).lower()
            elif block.type == BlockType.TEXT and "content" in props:
                match = query_lower in str(props["content"]).lower()
            elif block.type == BlockType.BUTTON and "label" in props:
                match = query_lower in str(props["label"]).lower()
            elif block.type == BlockType.IMAGE and ("alt" in props or "caption" in props):
                match = query_lower in str(props.get("alt", "")).lower() or query_lower in str(props.get("caption", "")).lower()

            if match:
                matched_blocks.append(block)

        return matched_blocks

class JobRepository(IJobRepository):
    def __init__(self, db: IJsonDatabaseService):
        self.db = db

    async def create(self, site_id: str) -> PublishJob:
        schema = await self.db.read()
        new_job = PublishJob(
            id=f"job_{uuid.uuid4().hex[:8]}",
            site_id=site_id,
            status=JobStatus.QUEUED
        )
        schema.publish_jobs.append(new_job)
        await self.db.write(schema)
        return new_job

    async def update_status(self, job_id: str, status: JobStatus, error_message: Optional[str] = None) -> PublishJob:
        schema = await self.db.read()
        for job in schema.publish_jobs:
            if job.id == job_id:
                job.status = status
                job.error_message = error_message
                if status in [JobStatus.COMPLETED, JobStatus.FAILED]:
                    job.completed_at = datetime.utcnow()
                await self.db.write(schema)
                return job
        raise ValueError(f"Job {job_id} not found")

    async def find_by_id(self, job_id: str) -> Optional[PublishJob]:
        schema = await self.db.read()
        for job in schema.publish_jobs:
            if job.id == job_id:
                return job
        return None

    async def find_latest_by_site_id(self, site_id: str) -> Optional[PublishJob]:
        schema = await self.db.read()
        site_jobs = [j for j in schema.publish_jobs if j.site_id == site_id]
        if not site_jobs:
            return None
        # Sort by created_at descending
        site_jobs.sort(key=lambda j: j.created_at, reverse=True)
        return site_jobs[0]

    async def find_next_queued(self) -> Optional[PublishJob]:
        schema = await self.db.read()
        for job in schema.publish_jobs:
            if job.status == JobStatus.QUEUED:
                return job
        return None
