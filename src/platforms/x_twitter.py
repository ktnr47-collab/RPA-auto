from __future__ import annotations

from playwright.sync_api import Page

from .base import BasePoster, PostContent


class XPoster(BasePoster):
    """X(旧Twitter)への投稿。

    注意: X側のUI変更によりセレクタ(data-testid等)が変わることがある。
    投稿に失敗する場合は、実際にログインした状態のブラウザで要素を確認し、
    本ファイルのセレクタを更新すること。
    """

    platform_name = "x"
    login_url = "https://x.com/login"
    compose_url = "https://x.com/compose/post"

    def _do_post(self, page: Page, content: PostContent) -> None:
        if not content.text and not content.media_paths:
            raise ValueError("投稿するテキストまたはメディアのどちらかを指定してください。")

        page.goto(self.compose_url)

        editor = page.get_by_test_id("tweetTextarea_0")
        editor.wait_for(state="visible", timeout=30000)

        if content.text:
            editor.click()
            editor.type(content.text, delay=20)

        if content.media_paths:
            file_input = page.locator('input[type="file"]').first
            file_input.set_input_files(content.media_paths)
            page.wait_for_timeout(3000)  # アップロード処理待ち

        post_button = page.get_by_test_id("tweetButton")
        post_button.wait_for(state="visible", timeout=15000)
        post_button.click()
        page.wait_for_timeout(3000)
