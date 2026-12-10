from pydantic import BaseModel, Field
from typing import Literal

class BrowserContext(BaseModel):
    source: Literal["chrome"] = "chrome"
    url: str = Field(default="", max_length=2000)
    title: str = Field(default="", max_length=500)
    selected_text: str = Field(default="", max_length=12000)
    page_text: str = Field(default="", max_length=30000)
    headings: list[str] = Field(default_factory=list, max_length=100)
    captured_at: str = ""

class DesktopStatus(BaseModel):
    source: Literal["desktop"] = "desktop"
    window_title: str = Field(default="", max_length=500)
    process_name: str = Field(default="", max_length=200)
    captured_at: str = ""

class ScreenshotRequest(BaseModel):
    screenshot_base64: str = Field(min_length=1, max_length=20_000_000)

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=8000)
    include_screenshot: bool = False
