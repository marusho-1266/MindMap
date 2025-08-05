"""
マインドマップのGUIビュー
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Optional, Callable
from models import Node, MindMap
from autosave import AutoSave


class NodeWidget:
    """ノードを表示するウィジェット"""
    
    def __init__(self, canvas: tk.Canvas, node: Node, x: int, y: int, 
                 on_click: Callable[[Node], None],
                 on_double_click: Callable[[Node], None]):
        self.canvas = canvas
        self.node = node
        self.x = x
        self.y = y
        self.on_click = on_click
        self.on_double_click = on_double_click
        
        # ノードの見た目
        self.width = 120
        self.height = 40
        self.radius = 5
        
        # 背景の四角形
        self.background = canvas.create_rectangle(
            x - self.width // 2, y - self.height // 2,
            x + self.width // 2, y + self.height // 2,
            fill="white", outline="black", width=2,
            tags=f"node_{node.id}"
        )
        
        # テキスト
        self.text_item = canvas.create_text(
            x, y, text=node.text, font=("Arial", 10),
            tags=f"node_{node.id}"
        )
        
        # イベントバインディング
        canvas.tag_bind(f"node_{node.id}", "<Double-Button-1>", self._on_double_click)
        # ドラッグ&ドロップ機能（クリックとドラッグを統合）
        canvas.tag_bind(f"node_{node.id}", "<Button-1>", self._on_drag_start)
        canvas.tag_bind(f"node_{node.id}", "<B1-Motion>", self._on_drag)
        canvas.tag_bind(f"node_{node.id}", "<ButtonRelease-1>", self._on_drag_end)
        print(f"ノード{node.id}のイベントバインディング設定完了")
        print(f"  - Button-1: {self._on_drag_start}")
        print(f"  - B1-Motion: {self._on_drag}")
        print(f"  - ButtonRelease-1: {self._on_drag_end}")
    
    def _on_click(self, event):
        self.on_click(self.node)
    
    def _on_double_click(self, event):
        self.on_double_click(self.node)
    
    def _on_drag_start(self, event):
        """ドラッグ開始"""
        print(f"ドラッグ開始イベント: ノードID={self.node.id}, x={event.x}, y={event.y}")
        # ドラッグ開始位置を記録
        self.canvas.drag_start_x = event.x
        self.canvas.drag_start_y = event.y
        # ドラッグフラグを設定
        self.canvas.is_dragging = True
        # MindMapViewのドラッグフラグも設定
        mind_map_view = self.canvas.winfo_toplevel().mind_map_view
        mind_map_view.is_dragging = True
        # MindMapViewのドラッグ開始処理を呼び出し
        mind_map_view.on_drag_start(self.node)
        # ドラッグ中のノードはクリック処理をスキップ
        print(f"ドラッグ開始位置を記録: drag_start_x={self.canvas.drag_start_x}, drag_start_y={self.canvas.drag_start_y}")
        return "break"
    
    def _on_drag(self, event):
        """ドラッグ中"""
        print(f"=== _on_drag メソッドが呼び出されました ===")
        print(f"ドラッグ中イベント呼び出し: ノードID={self.node.id}, 現在位置=({event.x}, {event.y})")
        
        # ドラッグ中のマウス位置でノードを検出（移動前に実行）
        mind_map_view = self.canvas.winfo_toplevel().mind_map_view
        print(f"check_drop_targetを呼び出し: x={event.x}, y={event.y}")
        mind_map_view.check_drop_target(event.x, event.y)
        
        # 移動量を計算
        dx = event.x - self.canvas.drag_start_x
        dy = event.y - self.canvas.drag_start_y
        # ノードを移動
        self.canvas.move(f"node_{self.node.id}", dx, dy)
        # 新しい位置を記録
        self.canvas.drag_start_x = event.x
        self.canvas.drag_start_y = event.y
        
        return "break"
    
    def _on_drag_end(self, event):
        """ドラッグ終了"""
        print(f"ドラッグ終了: is_dragging={self.canvas.is_dragging}")
        if self.canvas.is_dragging:
            # ドラッグ終了処理を呼び出し
            mind_map_view = self.canvas.winfo_toplevel().mind_map_view
            mind_map_view.on_drag_end(self.node)
            self.canvas.is_dragging = False
        # MindMapViewのドラッグフラグもリセット
        mind_map_view = self.canvas.winfo_toplevel().mind_map_view
        mind_map_view.is_dragging = False
        return "break"
    

    
    def update_position(self, x: int, y: int):
        """位置を更新"""
        self.x = x
        self.y = y
        
        # 背景の位置を更新
        self.canvas.coords(self.background,
                          x - self.width // 2, y - self.height // 2,
                          x + self.width // 2, y + self.height // 2)
        
        # テキストの位置を更新
        self.canvas.coords(self.text_item, x, y)
    
    def update_text(self, text: str):
        """テキストを更新"""
        self.canvas.itemconfig(self.text_item, text=text)
    
    def set_selected(self, selected: bool):
        """選択状態を設定"""
        if selected:
            # 選択時は青い背景と白い文字
            self.canvas.itemconfig(self.background, fill="lightblue", outline="blue", width=3)
            self.canvas.itemconfig(self.text_item, fill="black")
        else:
            # 非選択時は白い背景と黒い文字
            self.canvas.itemconfig(self.background, fill="white", outline="black", width=2)
            self.canvas.itemconfig(self.text_item, fill="black")
    
    def destroy(self):
        """ウィジェットを削除"""
        self.canvas.delete(f"node_{self.node.id}")


class MindMapView:
    """マインドマップのメインビュー"""
    
    def __init__(self, root: tk.Tk, mind_map: MindMap):
        self.root = root
        self.mind_map = mind_map
        self.node_widgets: dict[int, NodeWidget] = {}
        
        # ドラッグ&ドロップ状態
        self.dragged_node = None
        self.drop_target = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.is_dragging = False
        
        # 自動保存
        self.auto_save = AutoSave(mind_map, self._on_auto_save)
        
        self.setup_ui()
        self.setup_bindings()
        
        # rootウィンドウにmind_map_viewへの参照を追加
        self.root.mind_map_view = self
        
        # 自動保存を開始
        self.auto_save.start()
    
    def setup_ui(self):
        """UIの初期設定"""
        self.root.title("マインドマップツール")
        self.root.geometry("800x600")
        
        # メニューバー
        self.create_menu()
        
        # メインフレーム
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # キャンバス
        self.canvas = tk.Canvas(main_frame, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # スクロールバー
        h_scrollbar = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        v_scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)
        
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    def create_menu(self):
        """メニューバーを作成"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # ファイルメニュー
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="ファイル", menu=file_menu)
        file_menu.add_command(label="新規作成", command=self.new_mind_map, accelerator="Ctrl+N")
        file_menu.add_command(label="開く", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="保存", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_separator()
        file_menu.add_command(label="終了", command=self.root.quit, accelerator="Ctrl+Q")
        
        # 編集メニュー
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="編集", menu=edit_menu)
        edit_menu.add_command(label="元に戻す", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="やり直し", command=self.redo, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="子ノード追加", command=self.add_child_node, accelerator="Tab")
        edit_menu.add_command(label="兄弟ノード追加", command=self.add_sibling_node, accelerator="Enter")
        edit_menu.add_command(label="ノード削除", command=self.delete_selected_node, accelerator="Delete")
        edit_menu.add_command(label="ノード編集", command=self.edit_selected_node, accelerator="F2")
        
        # 表示メニュー
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="表示", menu=view_menu)
        view_menu.add_command(label="ズームイン", command=self.zoom_in, accelerator="Ctrl++")
        view_menu.add_command(label="ズームアウト", command=self.zoom_out, accelerator="Ctrl+-")
        view_menu.add_command(label="ズームリセット", command=self.reset_zoom, accelerator="Ctrl+0")
        
        # ヘルプメニュー
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="ヘルプ", menu=help_menu)
        help_menu.add_command(label="ショートカット一覧", command=self.show_shortcuts)
        help_menu.add_command(label="バージョン情報", command=self.show_version)
    
    def setup_bindings(self):
        """キーボードバインディング"""
        # 基本的なノード操作
        self.root.bind("<Tab>", self.add_child_node)
        self.root.bind("<Return>", self.add_sibling_node)
        self.root.bind("<Delete>", self.delete_selected_node)
        self.root.bind("<F2>", self.edit_selected_node)
        
        # 追加の便利なショートカット
        self.root.bind("<Control-n>", self.new_mind_map)  # 新規作成
        self.root.bind("<Control-o>", self.open_file)      # ファイルを開く
        self.root.bind("<Control-s>", self.save_file)      # 保存
        self.root.bind("<Control-a>", self.select_all_nodes)  # 全選択（将来実装予定）
        self.root.bind("<Escape>", self.clear_selection)   # 選択解除
        self.root.bind("<Control-q>", lambda e: self.root.quit())      # 終了
        
        # Undo/Redo
        self.root.bind("<Control-z>", self.undo)
        self.root.bind("<Control-y>", self.redo)
        
        # ズームショートカット
        self.root.bind("<Control-plus>", self.zoom_in)
        self.root.bind("<Control-minus>", self.zoom_out)
        self.root.bind("<Control-0>", self.reset_zoom)
        # 代替のズームショートカット（一部のキーボードで+/-が使えない場合）
        self.root.bind("<Control-Key-plus>", self.zoom_in)
        self.root.bind("<Control-Key-minus>", self.zoom_out)
        self.root.bind("<Control-Key-0>", self.reset_zoom)
        
        # キャンバス操作
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        # Windows環境での代替マウスホイールバインディング
        self.canvas.bind("<Button-4>", lambda e: self.zoom_in())
        self.canvas.bind("<Button-5>", lambda e: self.zoom_out())
        
        # パン操作（キャンバスの空いている部分を左クリック→ドラッグ）
        # ドラッグテストのため、パン機能は完全に無効化
        print("キャンバスのイベントバインディング設定完了（パン機能は完全に無効化）")
        
        # パン状態
        self.pan_start_x = 0
        self.pan_start_y = 0
        self.is_panning = False
        self.pan_scroll_factor = 0.2  # パン時のスクロール速度係数（0.1〜1.0）
        self.pan_start_item = None  # パン開始時のアイテムID
        
        # ズーム状態
        self.zoom_level = 1.0
        self._current_scale = 1.0
    
    def new_mind_map(self, event=None):
        """新しいマインドマップを作成"""
        self.mind_map = MindMap()
        self.mind_map.create_root()
        self.redraw()
    
    def open_file(self, event=None):
        """ファイルを開く"""
        filename = filedialog.askopenfilename(
            title="マインドマップを開く",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                self.mind_map.load_from_file(filename)
                self.redraw()
            except Exception as e:
                messagebox.showerror("エラー", f"ファイルを開けませんでした: {e}")
    
    def save_file(self, event=None):
        """ファイルを保存"""
        filename = filedialog.asksaveasfilename(
            title="マインドマップを保存",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                self.mind_map.save_to_file(filename)
                messagebox.showinfo("保存完了", "マインドマップを保存しました")
            except Exception as e:
                messagebox.showerror("エラー", f"保存できませんでした: {e}")
    
    def redraw(self):
        """キャンバスを再描画"""
        # ズームレベルを保存
        saved_zoom = getattr(self, 'zoom_level', 1.0)
        
        # 既存のウィジェットを削除
        for widget in self.node_widgets.values():
            widget.destroy()
        self.node_widgets.clear()
        
        # キャンバスをクリア
        self.canvas.delete("all")
        
        # ルートノードがない場合は作成
        if not self.mind_map.get_root():
            self.mind_map.create_root()
        
        # ノードを描画
        self.draw_node(self.mind_map.get_root(), 400, 300)
        
        # スクロール領域を設定
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)
        
        # 保存したズームレベルを復元
        self.zoom_level = saved_zoom
        # _current_scaleをリセット（新しい要素に適用するため）
        self._current_scale = 1.0
        
        # ズームレベルを適用（常に適用）
        if hasattr(self, 'zoom_level'):
            self._apply_zoom()
    
    def draw_node(self, node: Node, x: int, y: int, level: int = 0):
        """ノードを描画"""
        if not node:
            return
        
        # ノードウィジェットを作成
        widget = NodeWidget(
            self.canvas, node, x, y,
            self.on_node_click,
            self.on_node_double_click
        )
        self.node_widgets[node.id] = widget
        
        # 選択状態を設定
        selected = (node == self.mind_map.get_selected_node())
        widget.set_selected(selected)
        
        # 子ノードを描画
        child_spacing = 150
        total_width = len(node.children) * child_spacing
        start_x = x - total_width // 2
        
        for i, child in enumerate(node.children):
            child_x = start_x + i * child_spacing
            child_y = y + 100
            
            # 線を描画
            self.canvas.create_line(
                x, y + 20, child_x, child_y - 20,
                fill="black", width=2
            )
            
            # 子ノードを再帰的に描画
            self.draw_node(child, child_x, child_y, level + 1)
    
    def on_node_click(self, node: Node):
        """ノードがクリックされた時の処理"""
        print(f"on_node_click: node={node.id}, is_dragging={self.is_dragging}")
        # ドラッグ中でない場合のみ選択処理
        if not self.is_dragging:
            self.mind_map.select_node(node)
            self.redraw()
        else:
            # ドラッグ中の場合はドロップ先として設定
            print(f"ドロップ先として設定: {node.id}")
            self.drop_target = node
    
    def on_node_double_click(self, node: Node):
        """ノードがダブルクリックされた時の処理"""
        self.edit_node_text(node)
    
    def edit_node_text(self, node: Node):
        """ノードのテキストを編集"""
        dialog = tk.Toplevel(self.root)
        dialog.title("ノードを編集")
        dialog.geometry("300x120")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        # メインフレーム
        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 入力フィールド
        entry = ttk.Entry(main_frame, width=40)
        entry.insert(0, node.text)
        entry.pack(pady=(0, 20))
        entry.focus()
        entry.select_range(0, tk.END)
        
        def save_text():
            node.text = entry.get()
            self.redraw()
            dialog.destroy()
        
        def cancel():
            dialog.destroy()
        
        # ボタン
        button_frame = ttk.Frame(main_frame)
        button_frame.pack()
        
        ttk.Button(button_frame, text="保存", command=save_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="キャンセル", command=cancel).pack(side=tk.LEFT, padx=5)
        
        # Enterキーで保存
        entry.bind("<Return>", lambda e: save_text())
        entry.bind("<Escape>", lambda e: cancel())
    
    def add_child_node(self, event=None):
        """子ノードを追加"""
        if self.mind_map.get_selected_node():
            self.mind_map.add_child_to_selected("新しいノード")
            self.redraw()
            self._trigger_auto_save()
    
    def add_sibling_node(self, event=None):
        """兄弟ノードを追加"""
        if self.mind_map.get_selected_node():
            self.mind_map.add_sibling_to_selected("新しいノード")
            self.redraw()
            self._trigger_auto_save()
    
    def delete_selected_node(self, event=None):
        """選択中のノードを削除"""
        if self.mind_map.get_selected_node():
            self.mind_map.delete_selected_node()
            self.redraw()
            self._trigger_auto_save()
    
    def edit_selected_node(self, event=None):
        """選択中のノードを編集"""
        selected = self.mind_map.get_selected_node()
        if selected:
            self.edit_node_text(selected)
    
    def undo(self, event=None):
        """操作を元に戻す"""
        if self.mind_map.undo():
            self.redraw()
    
    def redo(self, event=None):
        """操作をやり直す"""
        if self.mind_map.redo():
            self.redraw()
    
    def select_all_nodes(self, event=None):
        """全ノードを選択（将来実装予定）"""
        # 現在は未実装、将来の機能拡張用
        messagebox.showinfo("情報", "全選択機能は将来実装予定です")
    
    def clear_selection(self, event=None):
        """選択を解除"""
        self.mind_map.select_node(None)
        self.redraw()
    
    def show_shortcuts(self):
        """ショートカット一覧を表示"""
        shortcuts = """
キーボードショートカット一覧

【ファイル操作】
Ctrl+N    新規作成
Ctrl+O    ファイルを開く
Ctrl+S    保存
Ctrl+Q    終了

【編集操作】
Ctrl+Z    元に戻す
Ctrl+Y    やり直し
Tab        子ノード追加
Enter      兄弟ノード追加
Delete     ノード削除
F2         ノード編集
Escape     選択解除

【表示操作】
Ctrl++    ズームイン
Ctrl+-    ズームアウト
Ctrl+0    ズームリセット
マウスホイール  ズーム
左クリック+ドラッグ  パン
        """
        messagebox.showinfo("ショートカット一覧", shortcuts)
    
    def show_version(self):
        """バージョン情報を表示"""
        version_info = """
マインドマップツール
Version 1.0.0

技術スタック:
- Python 3.x
- Tkinter

機能:
- 基本的なノード操作
- Undo/Redo機能
- ズーム・パン機能
- 自動保存機能
        """
        messagebox.showinfo("バージョン情報", version_info)
    
    def on_drag_start(self, node: Node):
        """ドラッグ開始"""
        print(f"MindMapView: ドラッグ開始 - ノードID: {node.id}")
        self.dragged_node = node
        self.is_dragging = True
        # ドラッグ中のノードを選択状態に設定
        self.mind_map.select_node(node)
        # ドラッグ中のノードを視覚的に強調
        if node.id in self.node_widgets:
            self.node_widgets[node.id].set_selected(True)
        # ドラッグ中のノードを一時的に透明にする（他のノードを検出しやすくするため）
        if node.id in self.node_widgets:
            widget = self.node_widgets[node.id]
            self.canvas.itemconfig(widget.background, fill="lightgray", outline="gray")
            self.canvas.itemconfig(widget.text_item, fill="gray")
            # ドラッグ中のノードを最背面に移動（他のノードが前面に来るように）
            self.canvas.tag_lower(f"node_{node.id}")
        # カーソルを変更
        self.canvas.config(cursor="hand2")
    
    def on_drag_end(self, node: Node):
        """ドラッグ終了"""
        print(f"MindMapView: ドラッグ終了 - dragged_node={self.dragged_node}, drop_target={self.drop_target}")
        if self.dragged_node and self.drop_target:
            # ノードの移動を実行
            self.move_node(self.dragged_node, self.drop_target)
            # 移動が実行された場合のみ再描画
            self.redraw()
        else:
            # 移動が実行されなかった場合、ドラッグ中のノードの見た目を元に戻す
            if self.dragged_node and self.dragged_node.id in self.node_widgets:
                widget = self.node_widgets[self.dragged_node.id]
                widget.set_selected(True)  # 選択状態を維持
                # ドラッグ中のノードのZ-orderを元に戻す（必要に応じて）
                # self.canvas.tag_raise(f"node_{self.dragged_node.id}")
        
        self.dragged_node = None
        self.drop_target = None
        self.is_dragging = False
        # カーソルを元に戻す
        self.canvas.config(cursor="")
    
    def check_drop_target(self, x: int, y: int):
        """ドラッグ中のマウス位置でドロップ先を検出"""
        print(f"check_drop_target開始: x={x}, y={y}, is_dragging={self.is_dragging}, dragged_node={self.dragged_node}")
        if not self.is_dragging or not self.dragged_node:
            print("ドラッグ中でないか、dragged_nodeが設定されていません")
            return
        
        # マウス位置のアイテムを取得（ドラッグ中のノードを除外して検索）
        items = self.canvas.find_closest(x, y)
        print(f"マウス位置のアイテム: {items}")
        if not items:
            self.drop_target = None
            print("マウス位置にアイテムがありません")
            return
        
        # アイテムのタグを取得
        tags = self.canvas.gettags(items[0])
        print(f"アイテムのタグ: {tags}")
        node_tag = None
        for tag in tags:
            if tag.startswith("node_"):
                node_tag = tag
                break
        
        if not node_tag:
            self.drop_target = None
            print("ノードタグが見つかりません")
            return
        
        # ノードIDを抽出
        node_id = int(node_tag.split("_")[1])
        print(f"検出されたノードID: {node_id}, ドラッグ中のノードID: {self.dragged_node.id}")
        
        # ドラッグ中のノードと同じノードは除外
        if node_id == self.dragged_node.id:
            # ドラッグ中のノードの上にある場合は、他のノードを検索
            print("ドラッグ中のノードの上にあります。他のノードを検索します...")
            # すべてのノードを検索して、マウス位置に最も近い別のノードを見つける
            all_items = self.canvas.find_withtag("node_*")
            closest_other_node = None
            min_distance = float('inf')
            print(f"検索対象のノード数: {len(all_items)}")
            
            for item in all_items:
                item_tags = self.canvas.gettags(item)
                for tag in item_tags:
                    if tag.startswith("node_"):
                        item_node_id = int(tag.split("_")[1])
                        if item_node_id != self.dragged_node.id:
                            # アイテムの中心位置を取得
                            bbox = self.canvas.bbox(item)
                            if bbox:
                                item_x = (bbox[0] + bbox[2]) // 2
                                item_y = (bbox[1] + bbox[3]) // 2
                                distance = ((x - item_x) ** 2 + (y - item_y) ** 2) ** 0.5
                                print(f"ノード {item_node_id}: 中心=({item_x}, {item_y}), マウス=({x}, {y}), 距離={distance:.1f}")
                                if distance < min_distance:
                                    min_distance = distance
                                    closest_other_node = item_node_id
                            break
            
            if closest_other_node and min_distance < 300:  # 300ピクセル以内のノードに拡大
                if closest_other_node in self.node_widgets:
                    target_node = self.node_widgets[closest_other_node].node
                    self.drop_target = target_node
                    print(f"近くのノードをドロップ先として検出: {target_node.id} (距離: {min_distance:.1f})")
                else:
                    self.drop_target = None
                    print(f"近くのノードID {closest_other_node} のウィジェットが見つかりません")
            else:
                self.drop_target = None
                print("近くに他のノードが見つかりません")
            return
        
        # ノードウィジェットからノードオブジェクトを取得
        if node_id in self.node_widgets:
            target_node = self.node_widgets[node_id].node
            if target_node != self.dragged_node:
                self.drop_target = target_node
                print(f"ドロップ先を検出: {target_node.id}")
            else:
                self.drop_target = None
                print("ターゲットノードがドラッグ中のノードと同じです")
        else:
            self.drop_target = None
            print(f"ノードID {node_id} のウィジェットが見つかりません")
    
    def move_node(self, source_node: Node, target_node: Node):
        """ノードを移動"""
        if source_node == target_node or source_node == self.mind_map.get_root():
            return
        
        # 操作前の状態を保存
        old_state = self.mind_map._get_state_snapshot()
        
        # ノードを移動
        if source_node.parent:
            source_node.parent.children.remove(source_node)
        
        source_node.parent = target_node
        target_node.children.append(source_node)
        
        # 操作履歴に追加
        def undo_func():
            self.mind_map._restore_state(old_state)
        
        def redo_func():
            if source_node.parent:
                source_node.parent.children.remove(source_node)
            source_node.parent = target_node
            target_node.children.append(source_node)
        
        from history import Operation, OperationType
        operation = Operation(
            OperationType.MOVE_NODE,
            {"source_id": source_node.id, "target_id": target_node.id},
            undo_func,
            redo_func
        )
        self.mind_map.history.add_operation(operation)
    
    def on_mouse_wheel(self, event):
        """マウスホイールでズーム"""
        # Windowsではevent.deltaが使用される（正の値が上、負の値が下）
        if hasattr(event, 'delta') and event.delta is not None:
            delta = event.delta
        else:
            # Linux/Macではevent.numが使用される（4が上、5が下）
            if hasattr(event, 'num') and event.num is not None:
                if event.num == 4:  # 上にスクロール
                    delta = 120
                elif event.num == 5:  # 下にスクロール
                    delta = -120
                else:
                    delta = 0
            else:
                delta = 0
        
        # デルタ値に基づいてズーム方向を決定
        # Windowsでは通常、正の値が上スクロール（ズームイン）、負の値が下スクロール（ズームアウト）
        if delta > 0:
            self.zoom_in()
        elif delta < 0:
            self.zoom_out()
        
        # イベントの伝播を停止（他のウィジェットに影響しないように）
        return "break"
    
    def zoom_in(self):
        """ズームイン"""
        # 現在のズームレベルを取得
        if not hasattr(self, 'zoom_level'):
            self.zoom_level = 1.0
        
        # ズームレベルを増加（最大2.0倍）
        if self.zoom_level < 2.0:
            self.zoom_level += 0.1
            self.zoom_level = round(self.zoom_level, 1)  # 小数点以下1桁に丸める
            self._apply_zoom()
    
    def zoom_out(self):
        """ズームアウト"""
        # 現在のズームレベルを取得
        if not hasattr(self, 'zoom_level'):
            self.zoom_level = 1.0
        
        # ズームレベルを減少（最小0.5倍）
        if self.zoom_level > 0.5:
            self.zoom_level -= 0.1
            self.zoom_level = round(self.zoom_level, 1)  # 小数点以下1桁に丸める
            self._apply_zoom()
    
    def _apply_zoom(self):
        """ズームを適用"""
        # キャンバスに要素があるかチェック
        canvas_items = self.canvas.find_all()
        
        if not canvas_items:
            return
        
        # 現在のズームレベルをリセットしてから新しいレベルを適用
        if hasattr(self, '_current_scale') and self._current_scale != 1.0:
            # 前回のスケールを元に戻す（1.0でない場合のみ）
            scale_factor = 1.0 / self._current_scale
            self.canvas.scale("all", 0, 0, scale_factor, scale_factor)
        
        # 新しいスケールを適用（1.0の場合でも適用）
        self.canvas.scale("all", 0, 0, self.zoom_level, self.zoom_level)
        self._current_scale = self.zoom_level
        
        # スクロール領域を更新
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)
    
    def reset_zoom(self, event=None):
        """ズームをリセット"""
        self.zoom_level = 1.0
        self._current_scale = 1.0
        self._apply_zoom()
    
    def on_canvas_press(self, event):
        """キャンバス押下（パン開始）"""
        # クリックした位置のアイテムを取得
        items = self.canvas.find_closest(event.x, event.y)
        
        if items:
            # アイテムが存在する場合、ノードかどうかをチェック
            tags = self.canvas.gettags(items[0])
            
            # ノードタグがある場合、クリック位置とノードの距離をチェック
            if any(tag.startswith("node_") for tag in tags):
                # ノードの境界ボックスを取得
                bbox = self.canvas.bbox(items[0])
                
                if bbox:
                    # クリック位置がノードの境界ボックス内にあるかチェック
                    x1, y1, x2, y2 = bbox
                    if (x1 <= event.x <= x2) and (y1 <= event.y <= y2):
                        # ノードの境界ボックス内をクリックした場合はパンを開始しない
                        return
        
        # 空いている部分がクリックされた場合、パンを開始
        self.is_panning = True
        self.pan_start_x = event.x
        self.pan_start_y = event.y
        self.pan_start_item = items[0] if items else None
        self.canvas.config(cursor="fleur")
    
    def on_canvas_drag(self, event):
        """キャンバスドラッグ（パン）"""
        if self.is_panning:
            dx = event.x - self.pan_start_x
            dy = event.y - self.pan_start_y
            
            # スクロール速度を調整（係数を小さくして速度を抑える）
            adjusted_dx = int(dx * self.pan_scroll_factor)
            adjusted_dy = int(dy * self.pan_scroll_factor)
            
            # キャンバスをスクロール
            self.canvas.xview_scroll(-adjusted_dx, "units")
            self.canvas.yview_scroll(-adjusted_dy, "units")
            
            self.pan_start_x = event.x
            self.pan_start_y = event.y
    
    def on_canvas_release(self, event):
        """キャンバス解放（パン終了）"""
        self.is_panning = False
        self.pan_start_item = None
        self.canvas.config(cursor="")
    
    def _on_auto_save(self):
        """自動保存コールバック"""
        # 自動保存時の処理（必要に応じて実装）
        pass
    
    def _trigger_auto_save(self):
        """操作後の自動保存をトリガー"""
        self.auto_save.save_on_operation() 