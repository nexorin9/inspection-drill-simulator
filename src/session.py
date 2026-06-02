"""
会话管理 - 实现演练会话管理，支持多人同时演练
"""
import threading
import time
from typing import Dict, Optional, List, Callable
from datetime import datetime, timedelta
from collections import defaultdict

from .models import DrillSession, DepartmentType, InspectionCategory


class SessionManager:
    """演练会话管理器"""

    def __init__(self, session_timeout: int = 3600):
        """
        初始化会话管理器

        Args:
            session_timeout: 会话超时时间（秒），默认1小时
        """
        self._sessions: Dict[str, DrillSession] = {}
        self._session_locks: Dict[str, threading.Lock] = {}
        self._session_states: Dict[str, str] = defaultdict(lambda: "pending")
        self._session_timestamps: Dict[str, datetime] = {}
        self._session_timeout = session_timeout
        self._cleanup_thread: Optional[threading.Thread] = None
        self._running = False
        self._state_change_callbacks: List[Callable[[str, str], None]] = []

    def create_session(
        self,
        session_id: str,
        department: DepartmentType,
        category: InspectionCategory,
        inspector: str = "模拟检查员"
    ) -> DrillSession:
        """
        创建新会话

        Args:
            session_id: 会话ID
            department: 科室类型
            category: 检查类别
            inspector: 检查人员

        Returns:
            创建的演练会话
        """
        if session_id in self._sessions:
            raise ValueError(f"会话 {session_id} 已存在")

        session = DrillSession(
            id=session_id,
            department=department,
            category=category,
            inspector=inspector
        )

        self._sessions[session_id] = session
        self._session_locks[session_id] = threading.Lock()
        self._session_states[session_id] = "pending"
        self._session_timestamps[session_id] = datetime.now()

        return session

    def get_session(self, session_id: str) -> Optional[DrillSession]:
        """
        获取会话

        Args:
            session_id: 会话ID

        Returns:
            会话对象，不存在则返回None
        """
        self._check_session_timeout(session_id)
        return self._sessions.get(session_id)

    def remove_session(self, session_id: str) -> bool:
        """
        销毁会话

        Args:
            session_id: 会话ID

        Returns:
            是否成功销毁
        """
        if session_id not in self._sessions:
            return False

        with self._session_locks.get(session_id, threading.Lock()):
            if session_id in self._sessions:
                del self._sessions[session_id]
            if session_id in self._session_locks:
                del self._session_locks[session_id]
            if session_id in self._session_states:
                del self._session_states[session_id]
            if session_id in self._session_timestamps:
                del self._session_timestamps[session_id]

        return True

    def get_session_state(self, session_id: str) -> Optional[str]:
        """
        获取会话状态

        Args:
            session_id: 会话ID

        Returns:
            会话状态，不存在则返回None
        """
        self._check_session_timeout(session_id)
        return self._session_states.get(session_id)

    def update_session_state(self, session_id: str, state: str) -> bool:
        """
        更新会话状态

        Args:
            session_id: 会话ID
            state: 新状态

        Returns:
            是否成功更新
        """
        if session_id not in self._sessions:
            return False

        old_state = self._session_states.get(session_id, "pending")
        with self._session_locks.get(session_id, threading.Lock()):
            self._session_states[session_id] = state
            self._session_timestamps[session_id] = datetime.now()

        # 触发状态变更回调
        self._notify_state_change(session_id, old_state, state)

        return True

    def _notify_state_change(self, session_id: str, old_state: str, new_state: str):
        """通知状态变更"""
        for callback in self._state_change_callbacks:
            try:
                callback(session_id, new_state)
            except Exception:
                pass

    def register_state_change_callback(self, callback: Callable[[str, str], None]):
        """
        注册状态变更回调

        Args:
            callback: 回调函数，签名为 (session_id, new_state)
        """
        self._state_change_callbacks.append(callback)

    def get_session_lock(self, session_id: str) -> threading.Lock:
        """
        获取会话锁

        Args:
            session_id: 会话ID

        Returns:
            会话锁
        """
        return self._session_locks.get(session_id, threading.Lock())

    def _check_session_timeout(self, session_id: str) -> bool:
        """
        检查会话是否超时

        Args:
            session_id: 会话ID

        Returns:
            会话是否已超时
        """
        if session_id not in self._session_timestamps:
            return False

        timestamp = self._session_timestamps[session_id]
        elapsed = (datetime.now() - timestamp).total_seconds()

        if elapsed > self._session_timeout:
            self.remove_session(session_id)
            return True

        return False

    def cleanup_expired_sessions(self) -> List[str]:
        """
        清理所有超时会话

        Returns:
            被清理的会话ID列表
        """
        cleaned = []
        session_ids = list(self._sessions.keys())

        for session_id in session_ids:
            if self._check_session_timeout(session_id):
                cleaned.append(session_id)

        return cleaned

    def start_cleanup_thread(self, interval: int = 60):
        """
        启动定期清理线程

        Args:
            interval: 清理间隔（秒）
        """
        if self._running:
            return

        self._running = True
        self._cleanup_thread = threading.Thread(
            target=self._cleanup_loop,
            args=(interval,),
            daemon=True
        )
        self._cleanup_thread.start()

    def stop_cleanup_thread(self):
        """停止定期清理线程"""
        self._running = False
        if self._cleanup_thread:
            self._cleanup_thread.join(timeout=5)
            self._cleanup_thread = None

    def _cleanup_loop(self, interval: int):
        """清理循环"""
        while self._running:
            time.sleep(interval)
            self.cleanup_expired_sessions()

    def get_active_sessions(self) -> List[DrillSession]:
        """
        获取所有活跃会话

        Returns:
            活跃会话列表
        """
        active = []
        for session_id in list(self._sessions.keys()):
            self._check_session_timeout(session_id)
            if session_id in self._sessions:
                state = self._session_states.get(session_id)
                if state in ("pending", "running"):
                    active.append(self._sessions[session_id])
        return active

    def get_sessions_by_department(self, department: DepartmentType) -> List[DrillSession]:
        """
        按科室获取会话

        Args:
            department: 科室类型

        Returns:
            该科室的会话列表
        """
        result = []
        for session in self.get_active_sessions():
            if session.department == department:
                result.append(session)
        return result

    def get_sessions_by_state(self, state: str) -> List[DrillSession]:
        """
        按状态获取会话

        Args:
            state: 会话状态

        Returns:
            该状态的会话列表
        """
        result = []
        for session_id, session_state in self._session_states.items():
            if session_state == state and session_id in self._sessions:
                result.append(self._sessions[session_id])
        return result

    def get_statistics(self) -> Dict:
        """
        获取会话统计信息

        Returns:
            统计信息字典
        """
        self.cleanup_expired_sessions()

        stats = {
            "total": len(self._sessions),
            "by_state": defaultdict(int),
            "by_department": defaultdict(int),
            "active_count": 0,
            "completed_count": 0
        }

        for session_id, state in self._session_states.items():
            stats["by_state"][state] += 1
            if state == "running":
                stats["active_count"] += 1
            elif state == "completed":
                stats["completed_count"] += 1

        for session in self._sessions.values():
            stats["by_department"][session.department.value] += 1

        return stats

    def touch_session(self, session_id: str) -> bool:
        """
        更新会话时间戳，防止超时

        Args:
            session_id: 会话ID

        Returns:
            是否成功更新
        """
        if session_id in self._session_timestamps:
            self._session_timestamps[session_id] = datetime.now()
            return True
        return False


class InMemorySessionStore:
    """内存会话存储（简单实现）"""

    def __init__(self):
        self._store: Dict[str, Dict] = {}

    def save(self, session_id: str, data: Dict) -> bool:
        """保存会话数据"""
        self._store[session_id] = {
            "data": data,
            "timestamp": datetime.now()
        }
        return True

    def load(self, session_id: str) -> Optional[Dict]:
        """加载会话数据"""
        entry = self._store.get(session_id)
        if entry:
            return entry["data"]
        return None

    def delete(self, session_id: str) -> bool:
        """删除会话数据"""
        if session_id in self._store:
            del self._store[session_id]
            return True
        return False

    def list_all(self) -> List[str]:
        """列出所有会话ID"""
        return list(self._store.keys())

    def clear(self):
        """清空所有会话"""
        self._store.clear()
