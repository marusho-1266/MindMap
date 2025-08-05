"""
自動保存機能
"""
import threading
import time
from typing import Optional, Callable
from models import MindMap


class AutoSave:
    """自動保存機能を管理するクラス"""
    
    def __init__(self, mind_map: MindMap, save_callback: Callable[[], None], 
                 interval: int = 300):  # 5分間隔
        self.mind_map = mind_map
        self.save_callback = save_callback
        self.interval = interval
        self.auto_save_file = "autosave.json"
        self.is_running = False
        self.thread = None
        self.last_save_time = 0
    
    def start(self):
        """自動保存を開始"""
        if not self.is_running:
            self.is_running = True
            self.thread = threading.Thread(target=self._auto_save_loop, daemon=True)
            self.thread.start()
    
    def stop(self):
        """自動保存を停止"""
        self.is_running = False
        if self.thread:
            self.thread.join()
    
    def _auto_save_loop(self):
        """自動保存ループ"""
        while self.is_running:
            try:
                current_time = time.time()
                if current_time - self.last_save_time >= self.interval:
                    self._perform_auto_save()
                    self.last_save_time = current_time
                time.sleep(10)  # 10秒ごとにチェック
            except Exception as e:
                print(f"自動保存エラー: {e}")
    
    def _perform_auto_save(self):
        """自動保存を実行"""
        try:
            if self.mind_map.get_root():
                self.mind_map.save_to_file(self.auto_save_file)
                print("自動保存完了")
        except Exception as e:
            print(f"自動保存に失敗: {e}")
    
    def save_on_operation(self):
        """操作後に保存"""
        try:
            if self.mind_map.get_root():
                self.mind_map.save_to_file(self.auto_save_file)
                self.last_save_time = time.time()
        except Exception as e:
            print(f"操作後保存に失敗: {e}")
    
    def load_auto_save(self) -> bool:
        """自動保存ファイルを読み込み"""
        try:
            if self.mind_map.get_root():
                self.mind_map.load_from_file(self.auto_save_file)
                return True
        except Exception as e:
            print(f"自動保存ファイルの読み込みに失敗: {e}")
        return False 