from __future__ import annotations

from playwright.sync_api import Page

from .base import BasePoster, PostContent


class ThreadsPoster(BasePoster):
    """Threadsへの投稿。

    注意: UI表示言語(日本語/英語)によってボタンのラベルが変わるため、
    アカウントの表示言語に合わせてラベル文字列("新規スレッド"等)を
    調整すること。
    """

    platform_name = "threads"
    login_url = "https://www.threads.net/login"
    home_url = "https://www.threads.net/"

    def _do_post(self, page: Page, content: PostContent) -> None:
        if not content.text and not content.media_paths:
            raise ValueError("投稿するテキストまたはメディアのどちらかを指定してください。")

        page.goto(self.home_url)

        compose_button = page.get_by_role("button", name="新規スレッド").first
        compose_button.wait_for(state="visible", timeout=15000)
        compose_button.click()

        textbox = page.get_by_role("textbox").first
        textbox.wait_for(state="visible", timeout=15000)

        if content.text:
            textbox.click()
            textbox.type(content.text, delay=20)

        if content.media_paths:
            file_input = page.locator('input[type="file"]').first
            file_input.set_input_files(content.media_paths)
            page.wait_for_timeout(2000)

        post_button = page.get_by_role("button", name="投稿", exact=True)
        post_button.wait_for(state="visible", timeout=15000)
        post_button.click()
        page.wait_for_timeout(3000)
