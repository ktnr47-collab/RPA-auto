from __future__ import annotations

from playwright.sync_api import Page

from .base import BasePoster, PostContent


class InstagramPoster(BasePoster):
    """Instagramへの投稿。

    Instagramはテキストのみの投稿に対応していないため、画像または動画が必須。
    Web版のUIはボット対策・A/Bテストの影響で頻繁に変わるため、投稿に失敗する
    場合はログイン済みブラウザで実際のボタン名/aria-labelを確認して
    セレクタを更新すること。
    """

    platform_name = "instagram"
    login_url = "https://www.instagram.com/accounts/login/"
    home_url = "https://www.instagram.com/"

    def _do_post(self, page: Page, content: PostContent) -> None:
        if not content.media_paths:
            raise ValueError("Instagramはテキストのみの投稿に対応していません。画像または動画を指定してください。")

        page.goto(self.home_url)

        new_post_button = page.get_by_role("link", name="新規投稿").first
        new_post_button.wait_for(state="visible", timeout=15000)
        new_post_button.click()

        file_input = page.locator('input[type="file"]').first
        file_input.wait_for(state="attached", timeout=15000)
        file_input.set_input_files(content.media_paths)

        # トリミング画面 -> フィルター画面、それぞれ「次へ」を2回押す
        for _ in range(2):
            next_button = page.get_by_role("button", name="次へ")
            next_button.wait_for(state="visible", timeout=20000)
            next_button.click()
            page.wait_for_timeout(1500)

        if content.text:
            caption_box = page.locator('textarea[aria-label="キャプションを入力…"]')
            caption_box.wait_for(state="visible", timeout=15000)
            caption_box.fill(content.text)

        share_button = page.get_by_role("button", name="シェア")
        share_button.wait_for(state="visible", timeout=15000)
        share_button.click()
        page.wait_for_timeout(5000)
