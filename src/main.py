"""
マインドマップツールのメインアプリケーション
"""
import tkinter as tk
from models import MindMap
from views import MindMapView


def main():
    """メインアプリケーション"""
    # Tkinterルートウィンドウを作成
    root = tk.Tk()
    
    # マインドマップモデルを作成
    mind_map = MindMap()
    mind_map.create_root("中心トピック")
    
    # ビューを作成
    view = MindMapView(root, mind_map)
    
    # アプリケーションを開始
    root.mainloop()


if __name__ == "__main__":
    main() 