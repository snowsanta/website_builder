import pytest
from unittest.mock import AsyncMock, MagicMock
from app.models import JsonDatabaseSchema, Site, Page, Block, BlockType, JobStatus, PublishJob
from app.repositories import SiteRepository, PageRepository, BlockRepository, JobRepository

@pytest.fixture
def mock_db_service():
    return AsyncMock()

@pytest.mark.asyncio
async def test_site_repository_create_appends_site(mock_db_service):
    schema = JsonDatabaseSchema(sites=[], pages=[], blocks=[], publish_jobs=[])
    mock_db_service.read.return_value = schema
    
    repo = SiteRepository(mock_db_service)
    new_site = await repo.create(title="New Site", slug="new-site")
    
    assert new_site.title == "New Site"
    assert new_site.slug == "new-site"
    assert new_site.is_published is False
    assert len(schema.sites) == 1
    assert schema.sites[0].id == new_site.id
    mock_db_service.write.assert_called_once_with(schema)

@pytest.mark.asyncio
async def test_site_repository_mark_as_published(mock_db_service):
    site = Site(id="s1", title="My Site", slug="my-site", is_published=False)
    schema = JsonDatabaseSchema(sites=[site], pages=[], blocks=[], publish_jobs=[])
    mock_db_service.read.return_value = schema
    
    repo = SiteRepository(mock_db_service)
    updated_site = await repo.mark_as_published("s1")
    
    assert updated_site.is_published is True
    assert schema.sites[0].is_published is True
    mock_db_service.write.assert_called_once_with(schema)

@pytest.mark.asyncio
async def test_site_repository_delete_cascades_to_pages_and_blocks(mock_db_service):
    """Verify that deleting a site successfully cascade deletes pages and blocks from schema."""
    site = Site(id="s1", title="Delete Target", slug="target")
    page = Page(id="p1", site_id="s1", title="Home", slug="index")
    block = Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={})
    
    schema = JsonDatabaseSchema(sites=[site], pages=[page], blocks=[block], publish_jobs=[])
    mock_db_service.read.return_value = schema
    
    repo = SiteRepository(mock_db_service)
    success = await repo.delete("s1")
    
    assert success is True
    assert len(schema.sites) == 0
    assert len(schema.pages) == 0
    assert len(schema.blocks) == 0
    mock_db_service.write.assert_called_once_with(schema)

@pytest.mark.asyncio
async def test_block_repository_search_blocks_matches_text_queries(mock_db_service):
    b1 = Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={"text": "Quick brown fox"})
    b2 = Block(id="b2", page_id="p1", type=BlockType.TEXT, order=1, properties={"content": "lazy dog jumps"})
    b3 = Block(id="b3", page_id="p1", type=BlockType.BUTTON, order=2, properties={"label": "Click me"})
    
    schema = JsonDatabaseSchema(sites=[], pages=[], blocks=[b1, b2, b3], publish_jobs=[])
    mock_db_service.read.return_value = schema
    
    repo = BlockRepository(mock_db_service)
    
    # Search matches HEADING 'Quick brown fox'
    results = await repo.search_blocks("brown")
    assert len(results) == 1
    assert results[0].id == "b1"
    
    # Search matches TEXT 'lazy dog jumps'
    results = await repo.search_blocks("jumps")
    assert len(results) == 1
    assert results[0].id == "b2"

    # Search matches nothing
    results = await repo.search_blocks("not_found")
    assert len(results) == 0

@pytest.mark.asyncio
async def test_block_repository_update_properties(mock_db_service):
    block = Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={"text": "Hello", "level": 1})
    schema = JsonDatabaseSchema(sites=[], pages=[], blocks=[block], publish_jobs=[])
    mock_db_service.read.return_value = schema
    
    repo = BlockRepository(mock_db_service)
    updated = await repo.update_properties("b1", {"text": "World", "level": 2})
    
    assert updated.properties["text"] == "World"
    assert updated.properties["level"] == 2
    assert schema.blocks[0].properties["text"] == "World"
    mock_db_service.write.assert_called_once_with(schema)

@pytest.mark.asyncio
async def test_job_repository_updates_status_and_time(mock_db_service):
    job = PublishJob(id="j1", site_id="s1", status=JobStatus.QUEUED)
    schema = JsonDatabaseSchema(sites=[], pages=[], blocks=[], publish_jobs=[job])
    mock_db_service.read.return_value = schema
    
    repo = JobRepository(mock_db_service)
    updated = await repo.update_status("j1", JobStatus.PROCESSING)
    
    assert updated.status == JobStatus.PROCESSING
    assert schema.publish_jobs[0].status == JobStatus.PROCESSING
    mock_db_service.write.assert_called_once_with(schema)
    
    completed = await repo.update_status("j1", JobStatus.COMPLETED)
    assert completed.status == JobStatus.COMPLETED
    assert completed.completed_at is not None
