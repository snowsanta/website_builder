from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import List, Dict, Any, Optional
from app.models import Site, Block, BlockType, PublishJob, JobStatus
from app.services import ISiteService, IBlockService, IPublishService, SiteService, BlockService, PublishService, StaticGeneratorService
from app.repositories import SiteRepository, PageRepository, BlockRepository, JobRepository
from app.database import JsonDatabaseService
from pydantic import BaseModel

site_router = APIRouter(prefix="/api/sites")
block_router = APIRouter(prefix="/api/blocks")
publish_router = APIRouter(prefix="/api/publish")

# --- Global Dependency Injection Setup ---
db_service = JsonDatabaseService("db.json")

site_repo = SiteRepository(db_service)
page_repo = PageRepository(db_service)
block_repo = BlockRepository(db_service)
job_repo = JobRepository(db_service)
generator_service = StaticGeneratorService()

site_service_instance = SiteService(site_repo, page_repo)
block_service_instance = BlockService(block_repo)
publish_service_instance = PublishService(job_repo, site_repo, page_repo, block_repo, generator_service)

def get_site_service() -> ISiteService:
    return site_service_instance

def get_block_service() -> IBlockService:
    return block_service_instance

def get_publish_service() -> IPublishService:
    return publish_service_instance


# --- Route DTO definitions ---
class CreateSiteDTO(BaseModel):
    title: str
    slug: str

class AddBlockDTO(BaseModel):
    page_id: str
    type: BlockType
    properties: Dict[str, Any]

class ReorderBlockDTO(BaseModel):
    direction: str


# --- API Path Handlers ---

@site_router.get("/", response_model=List[Site])
async def get_all_sites(q: Optional[str] = None, service: ISiteService = Depends(get_site_service)):
    return await service.get_all_sites(q)

@site_router.post("/create", response_model=Site)
async def create_site(dto: CreateSiteDTO, service: ISiteService = Depends(get_site_service)):
    return await service.create_site(dto.title, dto.slug)

@site_router.delete("/delete/{site_id}")
async def delete_site(site_id: str, service: ISiteService = Depends(get_site_service)):
    success = await service.delete_site(site_id)
    if not success:
        raise HTTPException(status_code=404, detail="Site not found")
    return {"success": True, "deleted_id": site_id}

@site_router.get("/get/{site_id}")
async def get_site_structure(site_id: str, service: ISiteService = Depends(get_site_service)):
    structure = await service.get_site_structure(site_id)
    if not structure:
        raise HTTPException(status_code=404, detail="Site not found")
    return structure

@block_router.post("/add", response_model=Block)
async def add_block(dto: AddBlockDTO, service: IBlockService = Depends(get_block_service)):
    return await service.add_block_to_page(dto.page_id, dto.type, dto.properties)

@block_router.patch("/{block_id}/properties", response_model=Block)
async def update_properties(block_id: str, properties: Dict[str, Any], service: IBlockService = Depends(get_block_service)):
    return await service.update_block_properties(block_id, properties)

@block_router.post("/{block_id}/reorder", response_model=List[Block])
async def reorder(block_id: str, dto: ReorderBlockDTO, service: IBlockService = Depends(get_block_service)):
    try:
        return await service.reorder_block(block_id, dto.direction)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@block_router.get("/search", response_model=List[Block])
async def search(q: str, type: Optional[BlockType] = None, service: IBlockService = Depends(get_block_service)):
    return await service.search_blocks(q, type)

@block_router.delete("/delete/{block_id}")
async def delete_block(block_id: str, service: IBlockService = Depends(get_block_service)):
    success = await service.remove_block(block_id)
    if not success:
        raise HTTPException(status_code=404, detail="Block not found")
    return {"success": True, "deleted_id": block_id}

@block_router.get("/page/{page_id}", response_model=List[Block])
async def get_blocks_by_page(page_id: str, service: IBlockService = Depends(get_block_service)):
    return await service.get_blocks_by_page(page_id)

@publish_router.post("/{site_id}")
async def publish_site_route(site_id: str, background_tasks: BackgroundTasks, service: IPublishService = Depends(get_publish_service)):
    try:
        job = await service.enqueue_publish_job(site_id)
        background_tasks.add_task(service.process_next_job)
        return {"jobId": job.id, "status": job.status}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@publish_router.get("/jobs/{job_id}", response_model=PublishJob)
async def get_job_status(job_id: str, service: IPublishService = Depends(get_publish_service)):
    try:
        return await service.get_job_status(job_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
