import tkinter as tk

class DragNodeDemo:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=400, height=300, bg="white")
        self.canvas.pack(fill="both", expand=True)

        # ノード（矩形＋テキスト）を作成
        self.node = self.canvas.create_rectangle(100, 100, 200, 150, fill="skyblue", tags="node")
        self.text = self.canvas.create_text(150, 125, text="ノード", tags="node")

        # ドラッグ用変数
        self.drag_data = {"x": 0, "y": 0}

        # バインディング
        self.canvas.tag_bind("node", "<Button-1>", self.on_drag_start)
        self.canvas.tag_bind("node", "<B1-Motion>", self.on_drag_move)
        self.canvas.tag_bind("node", "<ButtonRelease-1>", self.on_drag_end)

    def on_drag_start(self, event):
        # ドラッグ開始位置を記録
        self.drag_data["x"] = event.x
        self.drag_data["y"] = event.y

    def on_drag_move(self, event):
        # 移動量を計算
        dx = event.x - self.drag_data["x"]
        dy = event.y - self.drag_data["y"]
        # ノード（矩形＋テキスト）を移動
        self.canvas.move("node", dx, dy)
        # 新しい位置を記録
        self.drag_data["x"] = event.x
        self.drag_data["y"] = event.y

    def on_drag_end(self, event):
        # ドラッグ終了時の処理（今回は特になし）
        pass

if __name__ == "__main__":
    root = tk.Tk()
    root.title("ノードドラッグサンプル")
    app = DragNodeDemo(root)
    root.mainloop()