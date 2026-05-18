import pytest
import os
import shutil
import json
from playwright.sync_api import Page, expect

# Base URLs configuration
ADMIN_URL = "http://127.0.0.1:8000/admin"
PUBLIC_SITE_URL = "http://127.0.0.1:8000/sites/harsh01-portfolio/index.html"
DB_PATH = "db.json"
DB_BACKUP_PATH = "db.json.backup"

@pytest.fixture(autouse=True)
def run_around_tests():
    """Autouse fixture to back up db.json before each test, and restore it after."""
    if os.path.exists(DB_PATH):
        shutil.copy(DB_PATH, DB_BACKUP_PATH)
    yield
    if os.path.exists(DB_BACKUP_PATH):
        shutil.copy(DB_BACKUP_PATH, DB_PATH)
        os.remove(DB_BACKUP_PATH)


# --- Flow 1: User can see active websites ---
def test_flow_1_user_can_see_active_websites(page: Page):
    # Action: Navigate to the admin dashboard
    page.goto(ADMIN_URL)
    
    # Verify Logo and Dashboard Title
    expect(page.locator("header h1")).to_have_text("Mini Site Builder")
    
    # Verify Seeded Site "harsh01's Website Workspace" renders successfully
    card = page.locator("#card-site_harsh01")
    expect(card).to_be_visible()
    expect(card.locator("h3")).to_have_text("harsh01's Website Workspace")
    expect(card.locator(".site-slug")).to_have_text("/harsh01-portfolio")
    
    # Verify Stats counter panel displays loaded sites metrics
    expect(page.locator("#stat-total")).to_have_text("1")
    expect(page.locator("#stat-published")).to_have_text("1")


# --- Flow 2: User deletes a website, it doesn't show up on refresh ---
def test_flow_2_user_deletes_website(page: Page):
    page.goto(ADMIN_URL)
    
    card = page.locator("#card-site_harsh01")
    expect(card).to_be_visible()
    
    # Setup dialog interception handler to automatically click "OK" on confirmation warning dialogs
    def handle_dialog(dialog):
        assert "Are you absolutely sure you want to delete this site workspace?" in dialog.message
        dialog.accept()
        
    page.on("dialog", handle_dialog)
    
    # Action: Click the delete button on the site card
    card.locator("button:has-text('Delete')").click()
    
    # Assert card instantly transitions out of the DOM
    expect(card).to_be_hidden()
    
    # Action: Refresh the admin page
    page.reload()
    
    # Assert card remains deleted/hidden, and stats panels reflect deletion
    expect(page.locator("#card-site_harsh01")).to_be_hidden()
    expect(page.locator("#stat-total")).to_have_text("0")
    expect(page.locator("#stat-published")).to_have_text("0")


# --- Flow 3: User clicks create website, it goes directly to the create/edit page ---
def test_flow_3_user_clicks_create_website(page: Page):
    page.goto(ADMIN_URL)
    
    # Action: Fill out new site details
    page.fill("input#site-title", "Playwright Test Site")
    page.fill("input#site-slug", "playwright-slug")
    
    # Action: Submit the site creation form
    page.click("button.btn-submit")
    
    # Assert: Browser transitions directly to edit page
    page.wait_for_url("**/admin/edit?site_id=*")
    assert "/admin/edit" in page.url
    assert "site_id=" in page.url
    
    # Assert edit page header matches created site details
    expect(page.locator("#site-title-header")).to_contain_text("Playwright Test Site")
    expect(page.locator("#site-title-header")).to_contain_text("/playwright-slug")
    
    # Assert canvas list is empty for new site
    expect(page.locator(".empty-canvas h4")).to_have_text("Your Canvas is Empty")


# --- Flow 4: User edits website. Doesn't show up on live until published ---
def test_flow_4_user_edits_and_isolates_draft_until_published(page: Page):
    # Action: Open harsh01 site editor
    page.goto(f"{ADMIN_URL}/edit?site_id=site_harsh01")
    
    expect(page.locator("#site-title-header")).to_contain_text("harsh01's Website Workspace")
    
    # Action: Select TEXT Paragraph block component
    page.select_option("select#block-type-select", "TEXT")
    
    # Action: Fill in Paragraph text block property
    draft_message = "Playwright exclusive draft text block contents"
    page.fill("input#field-content", draft_message)
    page.fill("input#field-color", "#e11d48") # custom red color
    
    # Action: Click Insert Block
    page.click("button:has-text('Insert Content Block')")
    
    # Assert block is displayed inside the workspace canvas list
    last_card = page.locator(".canvas-blocks .block-card:last-child")
    expect(last_card).to_contain_text("TEXT")
    expect(last_card).to_contain_text(draft_message)
    
    # --- VERIFY DRAFT ISOLATION ---
    # Action: Load the live public portfolio site
    page.goto(PUBLIC_SITE_URL)
    
    # Assert that draft message is NOT visible (serving cached published snapshot)
    assert draft_message not in page.content()
    
    # --- PUBLISH SITE & VERIFY LIVE ---
    # Action: Go back to edit structure workspace
    page.goto(f"{ADMIN_URL}/edit?site_id=site_harsh01")
    
    # Setup dialog handler to automatically bypass completion alert dialogs
    page.on("dialog", lambda dialog: dialog.dismiss())
    
    # Action: Trigger Publish Site
    page.click("#publish-btn")
    
    # Assert badge transitions: Queued -> Processing -> Published
    badge = page.locator("#publish-badge")
    expect(badge).to_be_visible()
    
    # Wait until green Published checkmark badge is visible
    page.wait_for_selector("#publish-badge.published", timeout=10000)
    expect(badge).to_have_text("Published ✓")
    
    # Action: Reload the live public portfolio site
    page.goto(PUBLIC_SITE_URL)
    
    # Assert that draft message is now fully visible on the compiled index page!
    expect(page.locator("body")).to_contain_text(draft_message)
