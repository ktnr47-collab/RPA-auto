from __future__ import annotations

from playwright.sync_api import Page

from .base import BasePoster, PostContent


class TikTokPoster(BasePoster):
    """TikTokへの投稿。

    TikTokは動画ファイルの指定が必須。動画のアップロード・エンコード処理に
    時間がかかるため、待機時間(wait_for_timeout)は環境やファイルサイズに
    応じて調整すること。
    """

    platform_name = "tiktok"
    login_url = "https://www.tiktok.com/login"
    upload_url = "https://www.tiktok.com/tiktokstudio/upload"

    def _do_post(self, page: Page, content: PostContent) -> None:
        if not content.media_paths:
            raise ValueError("TikTokは動画ファイルの指定が必須です。")

        page.goto(self.upload_url)

        file_input = page.locator('input[type="file"]').first
        file_input.wait_for(state="attached", timeout=30000)
        file_input.set_input_files(content.media_paths[0])

        page.wait_for_timeout(8000)  # 動画アップロード・処理待ち

        if content.text:
            caption_box = page.locator('[contenteditable="true"]').first
            caption_box.wait_for(state="visible", timeout=30000)
            caption_box.click()
            caption_box.type(content.text, delay=20)

        post_button = page.get_by_role("button", name="投稿", exact=True)
        post_button.wait_for(state="visible", timeout=20000)
        post_button.click()
        page.wait_for_timeout(5000)
