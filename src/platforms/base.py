from __future__ import annotations

import abc
import logging
from pathlib import Path
from typing import List, Optional

from playwright.sync_api import Page, sync_playwright

logger = logging.getLogger(__name__)


class LoginRequiredError(Exception):
    """保存済みのログインセッションが存在しない場合に送出する。"""


class PostContent:
    def __init__(self, text: str = "", media_paths: Optional[List[str]] = None):
        self.text = text
        self.media_paths = media_paths or []

    def __repr__(self) -> str:
        return f"PostContent(text={self.text!r}, media_paths={self.media_paths!r})"


class BasePoster(abc.ABC):
    """各SNSプラットフォーム共通の処理(セッション管理・ブラウザ起動)を担う基底クラス。

    実際の投稿手順(ログイン後の画面操作)はサブクラスの `_do_post` に実装する。
    """

    platform_name: str = "base"
    login_url: str = ""

    def __init__(self, session_dir: Path, headless: bool = True, slow_mo: int = 0):
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.storage_state_path = self.session_dir / f"{self.platform_name}.json"
        self.headless = headless
        self.slow_mo = slow_mo

    def interactive_login(self) -> None:
        """ヘッドありブラウザを開き、ユーザーが手動でログインしたのちセッションを保存する。

        パスワードやMFAコードをスクリプトに持たせないよう、ログイン自体は
        必ず人間が行う設計にしている。
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=self.slow_mo)
            context = browser.new_context()
            page = context.new_page()
            page.goto(self.login_url)
            print(
                f"[{self.platform_name}] ブラウザでログインしてください。"
                "ログインが完了したら、このターミナルに戻ってEnterキーを押してください。"
            )
            input()
            context.storage_state(path=str(self.storage_state_path))
            browser.close()
        logger.info("%s のセッションを保存しました: %s", self.platform_name, self.storage_state_path)

    def _launch_context(self, p):
        if not self.storage_state_path.exists():
            raise LoginRequiredError(
                f"{self.platform_name} のログインセッションがありません。"
                f"先に `python -m src.main login {self.platform_name}` を実行してください。"
            )
        browser = p.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
        context = browser.new_context(storage_state=str(self.storage_state_path))
        return browser, context

    def post(self, content: PostContent) -> None:
        with sync_playwright() as p:
            browser, context = self._launch_context(p)
            page = context.new_page()
            try:
                self._do_post(page, content)
                # 投稿操作でセッション(Cookie)が更新されることがあるため保存し直す
                context.storage_state(path=str(self.storage_state_path))
            finally:
                browser.close()

    @abc.abstractmethod
    def _do_post(self, page: Page, content: PostContent) -> None:
        """ログイン済みページに対して実際の投稿操作を行う。サブクラスで実装する。"""
        raise NotImplementedError
