from dataclasses import dataclass, asdict
from datetime import datetime
from uuid import uuid4

def new_id(prefix): return f"{prefix}-{uuid4().hex[:8].upper()}"
def now_iso(): return datetime.now().astimezone().isoformat(timespec="seconds")

@dataclass
class Vehicle:
    plate: str
    vehicle_type: str
    owner: str = ""
    phone: str = ""
    def to_dict(self): return asdict(self)

@dataclass
class ParkingSlot:
    slot_id: str
    vehicle_type: str
    status: str = "free"
    def to_dict(self): return asdict(self)

@dataclass
class ParkingSession:
    session_id: str
    plate: str
    vehicle_type: str
    slot_id: str
    check_in: str
    check_out: str = ""
    fee: int = 0
    status: str = "active"
    def to_dict(self): return asdict(self)

@dataclass
class User:
    username: str
    full_name: str
    role: str
    def to_dict(self): return asdict(self)

@dataclass
class CustomerFeedback:
    """Danh gia cua khach va phan hoi tu nhan vien bai xe."""
    feedback_id: str
    customer_name: str
    category: str
    rating: int
    comment: str
    created_at: str
    plate: str = ""
    reply: str = ""
    replied_by: str = ""
    replied_at: str = ""
    def to_dict(self): return asdict(self)
