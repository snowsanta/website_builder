import os
import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from app.models import Site, Page, Block, PublishJob, BlockType, JobStatus, HeadingProperties, TextProperties, ButtonProperties, DividerProperties, ImageProperties
from app.repositories import ISiteRepository, IPageRepository, IBlockRepository, IJobRepository

class ISiteService(ABC):
    @abstractmethod
    async def create_site(self, title: str, slug: str) -> Site:
        pass

    @abstractmethod
    async def delete_site(self, site_id: str) -> bool:
        pass

    @abstractmethod
    async def get_all_sites(self, query: Optional[str] = None) -> List[Site]:
        pass

    @abstractmethod
    async def get_site_structure(self, site_id: str) -> Optional[Dict[str, Any]]:
        pass

class IBlockService(ABC):
    @abstractmethod
    async def add_block_to_page(self, page_id: str, block_type: BlockType, properties: Dict[str, Any]) -> Block:
        pass

    @abstractmethod
    async def update_block_properties(self, block_id: str, properties: Dict[str, Any]) -> Block:
        pass

    @abstractmethod
    async def remove_block(self, block_id: str) -> bool:
        pass

    @abstractmethod
    async def reorder_block(self, block_id: str, direction: str) -> List[Block]:
        pass

    @abstractmethod
    async def search_blocks(self, query: str, block_type: Optional[BlockType] = None) -> List[Block]:
        pass

    @abstractmethod
    async def get_blocks_by_page(self, page_id: str) -> List[Block]:
        pass

class IStaticGeneratorService(ABC):
    @abstractmethod
    async def generate_static_site(self, site: Site, pages_with_blocks: List[Dict[str, Any]], base_output_dir: str) -> str:
        pass

class IPublishService(ABC):
    @abstractmethod
    async def enqueue_publish_job(self, site_id: str) -> PublishJob:
        pass

    @abstractmethod
    async def get_job_status(self, job_id: str) -> PublishJob:
        pass

    @abstractmethod
    async def process_next_job(self) -> None:
        pass


# --- Concrete Service Implementations ---

class SiteService(ISiteService):
    def __init__(self, site_repo: ISiteRepository, page_repo: IPageRepository):
        self.site_repo = site_repo
        self.page_repo = page_repo

    async def create_site(self, title: str, slug: str) -> Site:
        # Create site configuration record
        new_site = await self.site_repo.create(title, slug)
        # Create a default "Home" index page automatically
        await self.page_repo.create(new_site.id, "Home", "index")
        return new_site

    async def delete_site(self, site_id: str) -> bool:
        site = await self.site_repo.find_by_id(site_id)
        if not site:
            return False
        
        site_slug = site.slug
        success = await self.site_repo.delete(site_id)
        if success:
            import shutil
            output_dir = os.path.join(os.getcwd(), "published-sites", site_slug)
            if os.path.exists(output_dir):
                try:
                    shutil.rmtree(output_dir)
                except Exception as e:
                    print(f"Warning: Could not delete static directory {output_dir}: {e}")
            return True
        return False

    async def get_all_sites(self, query: Optional[str] = None) -> List[Site]:
        return await self.site_repo.find_all(query)

    async def get_site_structure(self, site_id: str) -> Optional[Dict[str, Any]]:
        site = await self.site_repo.find_by_id(site_id)
        if not site:
            return None
        
        pages = await self.page_repo.find_by_site_id(site_id)
        pages_structure = []
        for page in pages:
            pages_structure.append(page)
            
        return {
            "site": site,
            "pages": pages_structure
        }

class BlockService(IBlockService):
    def __init__(self, block_repo: IBlockRepository):
        self.block_repo = block_repo

    async def add_block_to_page(self, page_id: str, block_type: BlockType, properties: Dict[str, Any]) -> Block:
        existing_blocks = await self.block_repo.find_by_page_id(page_id)
        # Find max 0-indexed sequence order and increment. If empty, start at 0.
        next_order = 0
        if existing_blocks:
            next_order = max(b.order for b in existing_blocks) + 1
            
        return await self.block_repo.create(page_id, block_type, next_order, properties)

    async def update_block_properties(self, block_id: str, properties: Dict[str, Any]) -> Block:
        return await self.block_repo.update_properties(block_id, properties)

    async def remove_block(self, block_id: str) -> bool:
        return await self.block_repo.delete(block_id)

    async def reorder_block(self, block_id: str, direction: str) -> List[Block]:
        target_block = await self.block_repo.find_by_id(block_id)
        if not target_block:
            raise ValueError(f"Block {block_id} not found")
            
        all_blocks = await self.block_repo.find_by_page_id(target_block.page_id)
        # Sort blocks strictly by order (0-indexed)
        all_blocks.sort(key=lambda b: b.order)
        
        idx = next((i for i, b in enumerate(all_blocks) if b.id == block_id), -1)
        if idx == -1:
            return all_blocks

        if direction == "UP":
            if idx == 0:
                return all_blocks  # Topmost block. safe no-op.
            neighbor = all_blocks[idx - 1]
            # Swap orders
            await self.block_repo.update_order(target_block.id, neighbor.order)
            await self.block_repo.update_order(neighbor.id, target_block.order)
            
        elif direction == "DOWN":
            if idx == len(all_blocks) - 1:
                return all_blocks  # Bottommost block. safe no-op.
            neighbor = all_blocks[idx + 1]
            # Swap orders
            await self.block_repo.update_order(target_block.id, neighbor.order)
            await self.block_repo.update_order(neighbor.id, target_block.order)

        # Re-fetch and sort blocks to return updated order
        updated = await self.block_repo.find_by_page_id(target_block.page_id)
        updated.sort(key=lambda b: b.order)
        return updated

    async def search_blocks(self, query: str, block_type: Optional[BlockType] = None) -> List[Block]:
        return await self.block_repo.search_blocks(query, block_type)

    async def get_blocks_by_page(self, page_id: str) -> List[Block]:
        blocks = await self.block_repo.find_by_page_id(page_id)
        blocks.sort(key=lambda b: b.order)
        return blocks


# --- HTML Renderers for Static Compiler ---

class BlockRenderer(ABC):
    @abstractmethod
    def render(self, properties: dict, all_pages: List[Page]) -> str:
        pass

class HeadingRenderer(BlockRenderer):
    def render(self, properties: dict, all_pages: List[Page]) -> str:
        props = HeadingProperties(**properties)
        return f'<h{props.level} class="block-heading text-{props.alignment}">{props.text}</h{props.level}>'

class TextRenderer(BlockRenderer):
    def render(self, properties: dict, all_pages: List[Page]) -> str:
        props = TextProperties(**properties)
        style_attr = f' style="color: {props.color};"' if props.color else ''
        return f'<p class="block-text"{style_attr}>{props.content}</p>'

class ButtonRenderer(BlockRenderer):
    def render(self, properties: dict, all_pages: List[Page]) -> str:
        props = ButtonProperties(**properties)
        # Map database target page slugs to relative filesystem static HTML filenames
        target_page = next((p for p in all_pages if p.slug == props.target_page_slug), None)
        href = f"./{target_page.slug}.html" if target_page else "#"
        return f'<a href="{href}" class="block-btn btn-{props.style}">{props.label}</a>'

class DividerRenderer(BlockRenderer):
    def render(self, properties: dict, all_pages: List[Page]) -> str:
        props = DividerProperties(**properties)
        return f'<hr class="block-divider thickness-{props.thickness} style-{props.style}" />'

class ImageRenderer(BlockRenderer):
    def render(self, properties: dict, all_pages: List[Page]) -> str:
        props = ImageProperties(**properties)
        caption_html = f'<figcaption class="block-image-caption">{props.caption}</figcaption>' if props.caption else ''
        return f'<figure class="block-image-container"><img src="{props.src}" alt="{props.alt}" class="block-image" />{caption_html}</figure>'

# class formButton(BlockRenderer):
#     def render(self, properties: dict, all_pages: List[Page], methods_to_support: dict) -> str:
#         props = ButtonProperties(**properties)
#         for method in methods_to_support:
#             script.append(method(key, target, ...))
#         return db.get(static_button(styling, text,))
#         return f'<button type="submit" class="block-btn btn-{props.style}">{props.label}</button>'

# Nested blocks
# block -> array of blocks
# order = (1,1,1) -> first block's -> first templated field's -> first element

# react style rendering
# templated html render (doing)
# Push templates into a constants file

# JS support
# inline + site level script

class BlockRendererFactory:
    def __init__(self):
        self._renderers = {
            BlockType.HEADING: HeadingRenderer(),
            BlockType.TEXT: TextRenderer(),
            BlockType.BUTTON: ButtonRenderer(),
            BlockType.DIVIDER: DividerRenderer(),
            BlockType.IMAGE: ImageRenderer()
        }

    def get_renderer(self, block_type: BlockType) -> BlockRenderer:
        renderer = self._renderers.get(block_type)
        if not renderer:
            raise ValueError(f"No renderer implementation found for {block_type}")
        return renderer

class StaticGeneratorService(IStaticGeneratorService):
    def __init__(self):
        self.factory = BlockRendererFactory()

    async def generate_static_site(self, site: Site, pages_with_blocks: List[Dict[str, Any]], base_output_dir: str) -> str:
        site_dir = os.path.join(base_output_dir, site.slug)
        os.makedirs(site_dir, exist_ok=True)

        all_pages = [p['page'] for p in pages_with_blocks]
        styles = self._get_embedded_styles()

        for page_entry in pages_with_blocks:
            page: Page = page_entry['page']
            blocks: List[Block] = page_entry['blocks']

            # Sort blocks strictly by 'order' attribute (0-indexed)
            sorted_blocks = sorted(blocks, key=lambda b: b.order)
            blocks_html = ""

            for block in sorted_blocks:
                try:
                    renderer = self.factory.get_renderer(block.type)
                    rendered_html = renderer.render(block.properties, all_pages)
                    blocks_html += f'<div class="block-container">\n  {rendered_html}\n</div>\n'
                except ValueError:
                    # Skip unmapped renderers cleanly
                    continue

            navigation_html = self._build_navigation_html(page.slug, all_pages)
            
            page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{page.title} - {site.title}</title>
  <style>{styles}</style>
</head>
<body>
  <header class="site-header">
    <div class="site-title">{site.title}</div>
    <nav class="site-nav">
      {navigation_html}
    </nav>
  </header>
  <main class="site-content">
    {blocks_html}
  </main>
</body>
</html>"""

            output_filepath = os.path.join(site_dir, f"{page.slug}.html")
            with open(output_filepath, "w", encoding="utf-8") as f:
                f.write(page_html)

        return site_dir

  # Help build the internal relative links
    def _build_navigation_html(self, current_slug: str, pages: List[Page]) -> str:
        nav_links = []
        for p in pages:
            active_class = ' active' if p.slug == current_slug else ''
            nav_links.append(f'<a class="nav-link{active_class}" href="./{p.slug}.html">{p.title}</a>')
        return "\n      ".join(nav_links)

    def _get_embedded_styles(self) -> str:
        return """
      body { font-family: 'Outfit', 'Inter', sans-serif; margin: 0; padding: 0; background: #f8fafc; color: #0f172a; }
      .site-header { display: flex; justify-content: space-between; align-items: center; padding: 1.5rem 2rem; background: #ffffff; border-bottom: 1px solid #e2e8f0; }
      .site-title { font-size: 1.25rem; font-weight: 700; color: #1e293b; }
      .site-nav a { margin-left: 1.5rem; text-decoration: none; color: #64748b; font-size: 0.95rem; }
      .site-nav a.active { color: #2563eb; font-weight: 600; }
      .site-content { max-width: 800px; margin: 2rem auto; padding: 0 1.5rem; }
      .block-container { margin-bottom: 1.5rem; }
      .block-heading { font-weight: 800; line-height: 1.2; color: #0f172a; }
      .block-heading.text-left { text-align: left; }
      .block-heading.text-center { text-align: center; }
      .block-heading.text-right { text-align: right; }
      .block-btn { display: inline-block; padding: 0.75rem 1.5rem; border-radius: 0.375rem; text-decoration: none; font-weight: 600; text-align: center; }
      .btn-primary { background: #2563eb; color: white; }
      .btn-secondary { background: #475569; color: white; }
      .btn-outline { border: 2px solid #2563eb; color: #2563eb; }
      .block-divider { border: 0; margin: 1.5rem 0; }
      .block-divider.thickness-thin { height: 1px; }
      .block-divider.thickness-medium { height: 3px; }
      .block-divider.thickness-thick { height: 5px; }
      .block-divider.style-solid { border-top-style: solid; background-color: #cbd5e1; }
      .block-divider.style-dashed { border-top: 2px dashed #cbd5e1; background: transparent; }
      .block-divider.style-dotted { border-top: 2px dotted #cbd5e1; background: transparent; }
      .block-image-container { margin: 1.5rem 0; text-align: center; }
      .block-image { max-width: 100%; height: auto; border-radius: 0.375rem; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); }
      .block-image-caption { font-size: 0.85rem; color: #64748b; margin-top: 0.5rem; font-style: italic; }
        """

class PublishService(IPublishService):
    def __init__(self, job_repo: IJobRepository, site_repo: ISiteRepository, page_repo: IPageRepository, block_repo: IBlockRepository, generator: IStaticGeneratorService):
        self.job_repo = job_repo
        self.site_repo = site_repo
        self.page_repo = page_repo
        self.block_repo = block_repo
        self.generator = generator

    async def enqueue_publish_job(self, site_id: str) -> PublishJob:
        # Make sure site exists before enqueuing publish tasks
        site = await self.site_repo.find_by_id(site_id)
        if not site:
            raise ValueError(f"Site {site_id} not found")
        return await self.job_repo.create(site_id)

    async def get_job_status(self, job_id: str) -> PublishJob:
        job = await self.job_repo.find_by_id(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        return job

    async def process_next_job(self) -> None:
        job = await self.job_repo.find_next_queued()
        if not job:
            return

        try:
            # Flip status to PROCESSING
            await self.job_repo.update_status(job.id, JobStatus.PROCESSING)
            
            # Simulate background queue processing delay (3 seconds)
            await asyncio.sleep(3)
            
            # Retrieve site structures
            site = await self.site_repo.find_by_id(job.site_id)
            if not site:
                raise ValueError(f"Site {job.site_id} not found")

            pages = await self.page_repo.find_by_site_id(site.id)
            pages_payload = []
            for page in pages:
                blocks = await self.block_repo.find_by_page_id(page.id)
                pages_payload.append({
                    "page": page,
                    "blocks": blocks
                })

            # Compile all relative page layout routes to file system
            output_dir = os.path.join(os.getcwd(), "published-sites")
            await self.generator.generate_static_site(site, pages_payload, output_dir)

            # Update states to COMPLETED and mark site flag
            await self.job_repo.update_status(job.id, JobStatus.COMPLETED)
            await self.site_repo.mark_as_published(site.id)

        except Exception as e:
            # Safe failures handler
            await self.job_repo.update_status(job.id, JobStatus.FAILED, str(e))
