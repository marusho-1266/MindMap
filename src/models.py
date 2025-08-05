"""
マインドマップのデータモデル
"""
import json
from typing import List, Optional, Dict, Any
from history import HistoryManager, Operation, OperationType


class Node:
    """マインドマップのノードを表すクラス"""
    
    def __init__(self, text: str = "", parent: Optional['Node'] = None):
        self.text = text
        self.parent = parent
        self.children: List[Node] = []
        self.id = id(self)  # 一意のID
        
        if parent:
            parent.children.append(self)
    
    def add_child(self, text: str = "") -> 'Node':
        """子ノードを追加"""
        child = Node(text, self)
        return child
    
    def add_sibling(self, text: str = "") -> 'Node':
        """兄弟ノードを追加"""
        if self.parent:
            return self.parent.add_child(text)
        else:
            # ルートノードの場合は新しいルートを作成
            return Node(text)
    
    def remove(self):
        """ノードを削除"""
        if self.parent:
            self.parent.children.remove(self)
            self.parent = None
    
    def get_root(self) -> 'Node':
        """ルートノードを取得"""
        if self.parent:
            return self.parent.get_root()
        return self
    
    def to_dict(self) -> Dict[str, Any]:
        """ノードを辞書形式に変換"""
        return {
            'id': self.id,
            'text': self.text,
            'children': [child.to_dict() for child in self.children]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Node':
        """辞書形式からノードを作成"""
        node = cls(data['text'])
        node.id = data['id']
        
        for child_data in data.get('children', []):
            child = cls.from_dict(child_data)
            child.parent = node
            node.children.append(child)
        
        return node


class MindMap:
    """マインドマップのメインモデル"""
    
    def __init__(self):
        self.root: Optional[Node] = None
        self.selected_node: Optional[Node] = None
        self.filename: Optional[str] = None
        self.history = HistoryManager()
    
    def create_root(self, text: str = "中心トピック") -> Node:
        """ルートノードを作成"""
        self.root = Node(text)
        self.selected_node = self.root
        return self.root
    
    def get_root(self) -> Optional[Node]:
        """ルートノードを取得"""
        return self.root
    
    def select_node(self, node: Node):
        """ノードを選択"""
        self.selected_node = node
    
    def get_selected_node(self) -> Optional[Node]:
        """選択中のノードを取得"""
        return self.selected_node
    
    def add_child_to_selected(self, text: str = "") -> Optional[Node]:
        """選択中のノードに子ノードを追加"""
        if self.selected_node:
            # 操作前の状態を保存
            old_state = self._get_state_snapshot()
            
            # ノードを追加
            new_node = self.selected_node.add_child(text)
            
            # 操作履歴に追加
            def undo_func():
                self._restore_state(old_state)
            
            def redo_func():
                self.selected_node.add_child(text)
            
            operation = Operation(
                OperationType.ADD_NODE,
                {"text": text, "parent_id": self.selected_node.id},
                undo_func,
                redo_func
            )
            self.history.add_operation(operation)
            
            return new_node
        return None
    
    def add_sibling_to_selected(self, text: str = "") -> Optional[Node]:
        """選択中のノードに兄弟ノードを追加"""
        if self.selected_node:
            # 操作前の状態を保存
            old_state = self._get_state_snapshot()
            
            # ノードを追加
            new_node = self.selected_node.add_sibling(text)
            
            # 操作履歴に追加
            def undo_func():
                self._restore_state(old_state)
            
            def redo_func():
                self.selected_node.add_sibling(text)
            
            operation = Operation(
                OperationType.ADD_NODE,
                {"text": text, "sibling_id": self.selected_node.id},
                undo_func,
                redo_func
            )
            self.history.add_operation(operation)
            
            return new_node
        return None
    
    def delete_selected_node(self):
        """選択中のノードを削除"""
        if self.selected_node and self.selected_node != self.root:
            # 操作前の状態を保存
            old_state = self._get_state_snapshot()
            deleted_node = self.selected_node
            
            # ノードを削除
            self.selected_node.remove()
            self.selected_node = self.root
            
            # 操作履歴に追加
            def undo_func():
                self._restore_state(old_state)
            
            def redo_func():
                deleted_node.remove()
                self.selected_node = self.root
            
            operation = Operation(
                OperationType.DELETE_NODE,
                {"deleted_node_id": deleted_node.id},
                undo_func,
                redo_func
            )
            self.history.add_operation(operation)
    
    def save_to_file(self, filename: str):
        """マインドマップをファイルに保存"""
        if self.root:
            data = self.root.to_dict()
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.filename = filename
    
    def load_from_file(self, filename: str):
        """ファイルからマインドマップを読み込み"""
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.root = Node.from_dict(data)
        self.selected_node = self.root
        self.filename = filename
    
    def _get_state_snapshot(self) -> dict:
        """現在の状態のスナップショットを取得"""
        if self.root:
            return {
                "root": self.root.to_dict(),
                "selected_node_id": self.selected_node.id if self.selected_node else None
            }
        return {"root": None, "selected_node_id": None}
    
    def _restore_state(self, state: dict):
        """状態を復元"""
        if state["root"]:
            self.root = Node.from_dict(state["root"])
            # 選択ノードを復元
            if state["selected_node_id"]:
                self._find_and_select_node(state["selected_node_id"])
            else:
                self.selected_node = self.root
        else:
            self.root = None
            self.selected_node = None
    
    def _find_and_select_node(self, node_id: int):
        """指定されたIDのノードを探して選択"""
        def find_node_recursive(node: Node) -> Optional[Node]:
            if node.id == node_id:
                return node
            for child in node.children:
                result = find_node_recursive(child)
                if result:
                    return result
            return None
        
        if self.root:
            found_node = find_node_recursive(self.root)
            if found_node:
                self.selected_node = found_node
            else:
                self.selected_node = self.root
    
    def undo(self) -> bool:
        """操作を元に戻す"""
        return self.history.undo()
    
    def redo(self) -> bool:
        """操作をやり直す"""
        return self.history.redo()
    
    def can_undo(self) -> bool:
        """Undo可能かどうか"""
        return self.history.can_undo()
    
    def can_redo(self) -> bool:
        """Redo可能かどうか"""
        return self.history.can_redo() 