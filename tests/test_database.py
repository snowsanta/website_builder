import pytest
from unittest.mock import patch, mock_open
from pydantic import ValidationError
from app.models import JsonDatabaseSchema, Site, Page, Block, BlockType
from app.database import JsonDatabaseService

@pytest.mark.asyncio
@patch("os.replace")
async def test_read_nonexistent_file_creates_default_empty_schema(mock_replace):
    """Verify that reading a missing db.json safely handles the FileNotFoundError and returns default schema."""
    
    # Custom side effect to simulate FileNotFoundError ONLY for the main database path, 
    # while allowing writing to the temp file successfully.
    def open_side_effect(filename, mode="r", *args, **kwargs):
        if filename == "nonexistent.json" and "r" in mode:
            raise FileNotFoundError()
        return mock_open()()

    with patch("builtins.open", side_effect=open_side_effect):
        service = JsonDatabaseService("nonexistent.json")
        schema = await service.read()
        assert isinstance(schema, JsonDatabaseSchema)
        assert len(schema.sites) == 0
        assert len(schema.pages) == 0

@pytest.mark.asyncio
@patch("os.replace")
async def test_read_parses_valid_json_successfully(mock_replace):
    """Verify that reading a structured db.json successfully populates Pydantic schemas."""
    valid_payload = (
        '{"sites": [{"id": "s1", "title": "My Site", "slug": "my-site", "is_published": true, "created_at": "2026-05-18T12:00:00", "updated_at": "2026-05-18T12:00:00"}],'
        '"pages": [{"id": "p1", "site_id": "s1", "title": "Home", "slug": "index"}],'
        '"blocks": [{"id": "b1", "page_id": "p1", "type": "HEADING", "order": 0, "properties": {"text": "Hello", "level": 1, "alignment": "center"}}],'
        '"publish_jobs": []}'
    )
    
    with patch("builtins.open", mock_open(read_data=valid_payload)):
        service = JsonDatabaseService("db.json")
        schema = await service.read()
        
        assert len(schema.sites) == 1
        assert schema.sites[0].title == "My Site"
        assert schema.sites[0].is_published is True
        
        assert len(schema.pages) == 1
        assert schema.pages[0].slug == "index"
        
        assert len(schema.blocks) == 1
        assert schema.blocks[0].type == BlockType.HEADING
        assert schema.blocks[0].order == 0
        assert schema.blocks[0].properties["text"] == "Hello"

@pytest.mark.asyncio
@patch("os.replace")
async def test_read_raises_validation_error_on_schema_mismatch(mock_replace):
    """Verify that loading a malformed JSON schema raises a Pydantic ValidationError."""
    malformed_payload = '{"sites": [{"id": "s1", "title": "Invalid Site"}]}'  # missing slug
    
    with patch("builtins.open", mock_open(read_data=malformed_payload)):
        service = JsonDatabaseService("db.json")
        with pytest.raises(ValidationError):
            await service.read()

@pytest.mark.asyncio
@patch("os.replace")
async def test_write_serializes_and_writes_data(mock_replace):
    """Verify that writing data dumps the clean serialized Pydantic payload to the filesystem."""
    schema = JsonDatabaseSchema(
        sites=[Site(id="s1", title="A", slug="a")],
        pages=[Page(id="p1", site_id="s1", title="H", slug="h")],
        blocks=[Block(id="b1", page_id="p1", type=BlockType.DIVIDER, order=0, properties={"thickness": "thin", "style": "solid"})]
    )
    
    m = mock_open()
    with patch("builtins.open", m):
        service = JsonDatabaseService("db.json")
        await service.write(schema)
        
        m.assert_called_once_with("db.json.tmp", "w", encoding="utf-8")
        written_string = "".join([call.args[0] for call in m().write.call_args_list])
        
        assert "s1" in written_string
        assert "DIVIDER" in written_string
        assert "thickness" in written_string
        mock_replace.assert_called_once_with("db.json.tmp", "db.json")
