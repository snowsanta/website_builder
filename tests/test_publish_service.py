import pytest
from unittest.mock import AsyncMock, MagicMock
from app.models import Site, Page, Block, BlockType, PublishJob, JobStatus
from app.services import PublishService

@pytest.fixture
def mock_repos():
    return {
        "job": AsyncMock(),
        "site": AsyncMock(),
        "page": AsyncMock(),
        "block": AsyncMock(),
        "generator": AsyncMock()
    }

@pytest.mark.asyncio
async def test_enqueue_publish_job(mock_repos):
    """Verify enqueuing a new job registers the record in the queue repository as QUEUED."""
    mock_repos["site"].find_by_id.return_value = Site(id="s1", title="Site", slug="s")
    mock_repos["job"].create.return_value = PublishJob(id="j1", site_id="s1", status=JobStatus.QUEUED)
    
    service = PublishService(
        mock_repos["job"], mock_repos["site"], mock_repos["page"], mock_repos["block"], mock_repos["generator"]
    )
    
    job = await service.enqueue_publish_job("s1")
    
    assert job.status == JobStatus.QUEUED
    mock_repos["job"].create.assert_called_once_with("s1")

@pytest.mark.asyncio
async def test_process_next_job_success(mock_repos):
    """Verify process_next_job runs the async snapshot task, generates static HTML, and flags status to COMPLETED."""
    queued_job = PublishJob(id="j1", site_id="s1", status=JobStatus.QUEUED)
    mock_repos["job"].find_next_queued.return_value = queued_job
    
    site = Site(id="s1", title="A", slug="a")
    pages = [Page(id="p1", site_id="s1", title="Home", slug="index")]
    blocks = [Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={"text": "H"})]
    
    mock_repos["site"].find_by_id.return_value = site
    mock_repos["page"].find_by_site_id.return_value = pages
    mock_repos["block"].find_by_page_id.return_value = blocks
    mock_repos["generator"].generate_static_site.return_value = "/published-sites/a"
    
    service = PublishService(
        mock_repos["job"], mock_repos["site"], mock_repos["page"], mock_repos["block"], mock_repos["generator"]
    )
    
    await service.process_next_job()
    
    # Check status transitioned
    mock_repos["job"].update_status.assert_any_call("j1", JobStatus.PROCESSING)
    mock_repos["job"].update_status.assert_any_call("j1", JobStatus.COMPLETED)
    
    # Check database mark as published is executed
    mock_repos["site"].mark_as_published.assert_called_once_with("s1")

@pytest.mark.asyncio
async def test_process_next_job_handles_failures(mock_repos):
    """Verify process_next_job catches compiler errors and updates the job status to FAILED with message details."""
    queued_job = PublishJob(id="j1", site_id="s1", status=JobStatus.QUEUED)
    mock_repos["job"].find_next_queued.return_value = queued_job
    
    site = Site(id="s1", title="A", slug="a")
    mock_repos["site"].find_by_id.return_value = site
    mock_repos["page"].find_by_site_id.return_value = []
    
    # Simulation of write failure or directory write permission failure in static generation
    mock_repos["generator"].generate_static_site.side_effect = PermissionError("Cannot write directory fake")
    
    service = PublishService(
        mock_repos["job"], mock_repos["site"], mock_repos["page"], mock_repos["block"], mock_repos["generator"]
    )
    
    await service.process_next_job()
    
    # Should transition processing -> failed
    mock_repos["job"].update_status.assert_any_call("j1", JobStatus.PROCESSING)
    mock_repos["job"].update_status.assert_any_call("j1", JobStatus.FAILED, "Cannot write directory fake")
    
    # Should NOT flag the site as published
    mock_repos["site"].mark_as_published.assert_not_called()

