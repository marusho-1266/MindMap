"""
操作履歴管理システム（Undo/Redo機能）
"""
from typing import List, Any, Callable
from enum import Enum
import copy


class OperationType(Enum):
    """操作の種類"""
    ADD_NODE = "add_node"
    DELETE_NODE = "delete_node"
    EDIT_NODE = "edit_node"
    MOVE_NODE = "move_node"


class Operation:
    """操作を表すクラス"""
    
    def __init__(self, operation_type: OperationType, data: dict, 
                 undo_func: Callable, redo_func: Callable):
        self.operation_type = operation_type
        self.data = data
        self.undo_func = undo_func
        self.redo_func = redo_func


class HistoryManager:
    """操作履歴を管理するクラス"""
    
    def __init__(self, max_history: int = 50):
        self.undo_stack: List[Operation] = []
        self.redo_stack: List[Operation] = []
        self.max_history = max_history
        self.is_undoing = False
        self.is_redoing = False
    
    def add_operation(self, operation: Operation):
        """操作を履歴に追加"""
        if self.is_undoing or self.is_redoing:
            return
        
        # 新しい操作を追加
        self.undo_stack.append(operation)
        
        # 履歴サイズを制限
        if len(self.undo_stack) > self.max_history:
            self.undo_stack.pop(0)
        
        # 新しい操作が追加されたので、redoスタックをクリア
        self.redo_stack.clear()
    
    def can_undo(self) -> bool:
        """Undo可能かどうか"""
        return len(self.undo_stack) > 0
    
    def can_redo(self) -> bool:
        """Redo可能かどうか"""
        return len(self.redo_stack) > 0
    
    def undo(self):
        """最後の操作を元に戻す"""
        if not self.can_undo():
            return False
        
        self.is_undoing = True
        try:
            operation = self.undo_stack.pop()
            operation.undo_func()
            self.redo_stack.append(operation)
            return True
        finally:
            self.is_undoing = False
    
    def redo(self):
        """最後に元に戻した操作をやり直す"""
        if not self.can_redo():
            return False
        
        self.is_redoing = True
        try:
            operation = self.redo_stack.pop()
            operation.redo_func()
            self.undo_stack.append(operation)
            return True
        finally:
            self.is_redoing = False
    
    def clear(self):
        """履歴をクリア"""
        self.undo_stack.clear()
        self.redo_stack.clear() 