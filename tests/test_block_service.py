import pytest
from unittest.mock import AsyncMock, MagicMock
from app.models import Block, BlockType
from app.services import BlockService

@pytest.fixture
def mock_block_repo():
    return AsyncMock()

@pytest.mark.asyncio
async def test_add_block_to_page_sets_max_order(mock_block_repo):
    """Verify that adding a new block calculates the max order on the page and appends the block, 0-indexed."""
    # Page has blocks with orders: 0, 1, 2
    existing_blocks = [
        Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={}),
        Block(id="b2", page_id="p1", type=BlockType.TEXT, order=1, properties={}),
        Block(id="b3", page_id="p1", type=BlockType.DIVIDER, order=2, properties={})
    ]
    mock_block_repo.find_by_page_id.return_value = existing_blocks
    mock_block_repo.create.return_value = Block(id="b4", page_id="p1", type=BlockType.BUTTON, order=3, properties={"label": "Click"})
    
    service = BlockService(mock_block_repo)
    new_block = await service.add_block_to_page("p1", BlockType.BUTTON, {"label": "Click"})
    
    assert new_block.order == 3
    mock_block_repo.create.assert_called_once_with("p1", BlockType.BUTTON, 3, {"label": "Click"})

@pytest.mark.asyncio
async def test_reorder_block_up_swaps_order_correctly(mock_block_repo):
    """Verify reordering a block UP shifts positions successfully (e.g., block at order 2 moves to order 1, block at order 1 moves to order 2)."""
    b1 = Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={})
    b2 = Block(id="b2", page_id="p1", type=BlockType.TEXT, order=1, properties={})
    b3 = Block(id="b3", page_id="p1", type=BlockType.BUTTON, order=2, properties={})
    
    mock_block_repo.find_by_page_id.return_value = [b1, b2, b3]
    mock_block_repo.find_by_id.return_value = b3  # Target block to move UP
    
    service = BlockService(mock_block_repo)
    updated_blocks = await service.reorder_block("b3", "UP")
    
    # b3 should go to order 1, b2 should go to order 2
    mock_block_repo.update_order.assert_any_call("b3", 1)
    mock_block_repo.update_order.assert_any_call("b2", 2)

@pytest.mark.asyncio
async def test_reorder_block_up_topmost_is_no_op(mock_block_repo):
    """Verify that attempting to reorder the topmost block (order 0) UP is handled as a safe no-op."""
    b1 = Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={})
    b2 = Block(id="b2", page_id="p1", type=BlockType.TEXT, order=1, properties={})
    
    mock_block_repo.find_by_page_id.return_value = [b1, b2]
    mock_block_repo.find_by_id.return_value = b1  # Topmost block
    
    service = BlockService(mock_block_repo)
    await service.reorder_block("b1", "UP")
    
    mock_block_repo.update_order.assert_not_called()

@pytest.mark.asyncio
async def test_reorder_block_down_bottommost_is_no_op(mock_block_repo):
    """Verify that attempting to reorder the bottommost block DOWN is handled as a safe no-op."""
    b1 = Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={})
    b2 = Block(id="b2", page_id="p1", type=BlockType.TEXT, order=1, properties={})
    
    mock_block_repo.find_by_page_id.return_value = [b1, b2]
    mock_block_repo.find_by_id.return_value = b2  # Bottommost block
    
    service = BlockService(mock_block_repo)
    await service.reorder_block("b2", "DOWN")
    
    mock_block_repo.update_order.assert_not_called()
