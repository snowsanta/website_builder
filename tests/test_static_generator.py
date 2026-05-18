import pytest
import os
from unittest.mock import patch, mock_open
from app.models import Site, Page, Block, BlockType
from app.services import StaticGeneratorService

@pytest.mark.asyncio
async def test_static_generator_sorts_and_renders_blocks_sequentially():
    """Verify that blocks are rendered in order based on their 'order' attribute, regardless of their sequence in the input array."""
    site = Site(id="s1", title="T Site", slug="ts")
    page = Page(id="p1", site_id="s1", title="Home", slug="index")
    
    # Block with order 1 is placed first in list; Block with order 0 placed second.
    blocks = [
        Block(id="b2", page_id="p1", type=BlockType.TEXT, order=1, properties={"content": "Second element content"}),
        Block(id="b1", page_id="p1", type=BlockType.HEADING, order=0, properties={"text": "First element content", "level": 1, "alignment": "left"})
    ]
    
    pages_payload = [{"page": page, "blocks": blocks}]
    
    m = mock_open()
    with patch("builtins.open", m), patch("os.makedirs"):
        service = StaticGeneratorService()
        await service.generate_static_site(site, pages_payload, "/fake_output")
        
        # Gather written file content
        m.assert_called_once_with(os.path.join("/fake_output", "ts", "index.html"), "w", encoding="utf-8")
        written_html = "".join([call.args[0] for call in m().write.call_args_list])
        
        # Assert First element content appears before Second element content in html output string
        idx_heading = written_html.find("First element content")
        idx_text = written_html.find("Second element content")
        
        assert idx_heading != -1
        assert idx_text != -1
        assert idx_heading < idx_text

@pytest.mark.asyncio
async def test_button_block_compiles_to_correct_relative_slug_href():
    """Verify that a button targeting page slug 'contact-us' compiles href strictly to relative path './contact-us.html'."""
    site = Site(id="s1", title="T Site", slug="ts")
    home_page = Page(id="p1", site_id="s1", title="Home", slug="index")
    contact_page = Page(id="p2", site_id="s1", title="Contact", slug="contact-us")
    
    blocks = [
        Block(id="b1", page_id="p1", type=BlockType.BUTTON, order=0, properties={
            "label": "Get In Touch", 
            "target_page_slug": "contact-us",
            "style": "primary"
        })
    ]
    
    pages_payload = [
        {"page": home_page, "blocks": blocks},
        {"page": contact_page, "blocks": []}
    ]
    
    m = mock_open()
    with patch("builtins.open", m), patch("os.makedirs"):
        service = StaticGeneratorService()
        await service.generate_static_site(site, pages_payload, "/fake_output")
        
        written_html = "".join([call.args[0] for call in m().write.call_args_list])
        
        # Home page index.html should contain relative href mapping to contact-us
        assert 'href="./contact-us.html"' in written_html
        assert 'Get In Touch' in written_html

@pytest.mark.asyncio
async def test_divider_block_renders_with_styling_attributes():
    """Verify that divider blocks correctly compile to HR elements with styling attributes."""
    site = Site(id="s1", title="T Site", slug="ts")
    page = Page(id="p1", site_id="s1", title="Home", slug="index")
    
    blocks = [
        Block(id="b1", page_id="p1", type=BlockType.DIVIDER, order=0, properties={
            "thickness": "medium", 
            "style": "dashed"
        })
    ]
    
    pages_payload = [{"page": page, "blocks": blocks}]
    
    m = mock_open()
    with patch("builtins.open", m), patch("os.makedirs"):
        service = StaticGeneratorService()
        await service.generate_static_site(site, pages_payload, "/fake_output")
        
        written_html = "".join([call.args[0] for call in m().write.call_args_list])
        
        assert '<hr class="block-divider thickness-medium style-dashed"' in written_html
