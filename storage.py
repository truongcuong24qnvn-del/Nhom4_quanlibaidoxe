import json, hashlib, random
from datetime import datetime, timedelta
from config import DATA_DIR, DATA_FILE, USER_FILE, BACKUP_DIR

class JsonStorage:
    """Doc/ghi JSON, tao demo va sao luu truoc khi cap nhat."""
    def __init__(self):
        DATA_DIR.mkdir(parents=True,exist_ok=True); BACKUP_DIR.mkdir(parents=True,exist_ok=True)
        if not DATA_FILE.exists(): self.write(self.demo_data(),backup=False)
    @staticmethod
    def validate_data(data):
        required=("users","vehicles","slots","sessions","rates","prices","feedback")
        if not isinstance(data,dict) or not all(k in data for k in required): raise ValueError("Thieu truong du lieu bat buoc")
        if any(not isinstance(data[k],list) for k in ("users","vehicles","slots","sessions","feedback")): raise ValueError("Danh sach du lieu JSON khong hop le")
        if not isinstance(data["rates"],dict) or not isinstance(data["prices"],dict): raise ValueError("Ty gia hoac don gia khong hop le")
        for key in ("Xe may","O to"):
            price=data["prices"].get(key)
            if not isinstance(price,(int,float)) or isinstance(price,bool) or price<0: raise ValueError("Don gia xe khong hop le")
        def unique(values,label):
            try: duplicated=len(values)!=len(set(values))
            except TypeError as exc: raise ValueError(f"{label} JSON khong hop le") from exc
            if duplicated: raise ValueError(f"{label} bi trung")
        for row in data["users"]:
            if not isinstance(row,dict) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in ("username","password_hash","full_name")) or row.get("role") not in ("admin","customer"): raise ValueError("Tai khoan JSON khong hop le")
            if not isinstance(row.get("phone",""),str): raise ValueError("So dien thoai tai khoan khong hop le")
        unique([u["username"].lower() for u in data["users"]],"Ten tai khoan")
        if not any(u["role"]=="admin" for u in data["users"]): raise ValueError("Du lieu can it nhat mot tai khoan quan tri")
        for row in data["vehicles"]:
            if not isinstance(row,dict) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in ("plate","vehicle_type")) or row["vehicle_type"] not in ("Xe may","O to"): raise ValueError("Ho so phuong tien JSON khong hop le")
            if not isinstance(row.get("customer_username",""),str): raise ValueError("Lien ket tai khoan xe khong hop le")
        unique([v["plate"] for v in data["vehicles"]],"Bien so")
        vehicle_by_plate={v["plate"]:v for v in data["vehicles"]}
        for row in data["slots"]:
            if not isinstance(row,dict) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in ("slot_id","vehicle_type","status")) or row["vehicle_type"] not in ("Xe may","O to") or row["status"] not in ("free","occupied","maintenance"): raise ValueError("Vi tri do JSON khong hop le")
        unique([s["slot_id"] for s in data["slots"]],"Ma vi tri")
        slot_by_id={s["slot_id"]:s for s in data["slots"]}; active_slots=set(); active_plates=set()
        for row in data["sessions"]:
            if not isinstance(row,dict) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in ("session_id","plate","vehicle_type","slot_id","check_in","status")): raise ValueError("Luot gui xe JSON khong hop le")
            if not isinstance(row.get("customer_username",""),str): raise ValueError("Lien ket tai khoan luot gui xe khong hop le")
            if row["vehicle_type"] not in ("Xe may","O to") or row["status"] not in ("active","closed") or not isinstance(row.get("fee"),(int,float)) or isinstance(row.get("fee"),bool) or row["fee"]<0: raise ValueError("Trang thai hoac phi luot gui khong hop le")
            try: entered=datetime.fromisoformat(row["check_in"])
            except (TypeError,ValueError) as exc: raise ValueError("Thoi diem vao khong hop le") from exc
            hourly_rate=row.get("hourly_rate")
            if "hourly_rate" in row and (not isinstance(hourly_rate,(int,float)) or isinstance(hourly_rate,bool) or hourly_rate<0): raise ValueError("Don gia da chot cua luot gui khong hop le")
            assigned_slot=slot_by_id.get(row["slot_id"])
            if not assigned_slot or assigned_slot["vehicle_type"]!=row["vehicle_type"]: raise ValueError("Loai xe khong phu hop voi vi tri trong lich su")
            if row["status"]=="active":
                slot=assigned_slot
                if not slot or slot["status"]!="occupied" or slot["vehicle_type"]!=row["vehicle_type"]: raise ValueError("O do cua luot dang gui khong dong bo")
                vehicle=vehicle_by_plate.get(row["plate"])
                if not vehicle or vehicle["vehicle_type"]!=row["vehicle_type"]: raise ValueError("Ho so xe cua luot dang gui khong dong bo")
                if row["slot_id"] in active_slots or row["plate"] in active_plates: raise ValueError("Xe hoac vi tri bi trung luot dang gui")
                active_slots.add(row["slot_id"]); active_plates.add(row["plate"])
            else:
                if not row.get("check_out"): raise ValueError("Luot da dong can co thoi diem ra")
                try: exited=datetime.fromisoformat(row["check_out"])
                except (TypeError,ValueError) as exc: raise ValueError("Thoi diem ra khong hop le") from exc
                if (entered.tzinfo is None)!=(exited.tzinfo is None) or exited<entered: raise ValueError("Thoi diem ra phai sau thoi diem vao")
        occupied={s["slot_id"] for s in data["slots"] if s["status"]=="occupied"}
        if occupied!=active_slots: raise ValueError("Danh sach o dang co xe khong khop voi luot gui dang mo")
        unique([s["session_id"] for s in data["sessions"]],"Ma luot gui")
        for currency,rate in data["rates"].items():
            if not isinstance(rate,dict) or not isinstance(rate.get("rate"),(int,float)) or isinstance(rate.get("rate"),bool) or rate["rate"]<=0: raise ValueError(f"Ty gia {currency} khong hop le")
        unique([x.get("feedback_id") for x in data["feedback"] if isinstance(x,dict)],"Ma phan hoi")
        for row in data["feedback"]:
            if not isinstance(row,dict) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in ("feedback_id","customer_name","category","comment","created_at")) or not isinstance(row.get("rating"),int) or isinstance(row.get("rating"),bool) or not 1<=row["rating"]<=5:
                raise ValueError("Phan hoi khach hang trong JSON khong hop le")
            if not isinstance(row.get("customer_username",""),str): raise ValueError("Lien ket danh gia voi tai khoan khong hop le")
            for key in ("plate","reply","replied_by","replied_at"):
                if not isinstance(row.get(key,""),str): raise ValueError("Thong tin tra loi phan hoi khong hop le")
        return data
    @staticmethod
    def demo_data():
        names=["Nguyễn Minh Anh","Trần Gia Huy","Lê Hoàng Nam","Phạm Thu Hà","Võ Quốc Bảo","Đặng Ngọc Linh","Bùi Thanh Tùng","Đỗ Khánh Vy","Ngô Đức Long","Phan Mai Chi","Dương Anh Khoa","Hoàng Bảo Trâm","Vũ Nhật Minh","Đinh Hải Yến","Cao Tuấn Kiệt","Lý Ngọc Hân","Trương Gia Bảo","Mai Thùy Dương"]
        vehicles=[]
        for i,name in enumerate(names):
            vehicles.append({"id":f"V{i+1:03}","plate":f"59A{i+1}-{123+i*107}.{45+i}" if i<9 else f"51K-{str(45678+i*117)[:3]}.{10+i:02}","vehicle_type":"Xe may" if i<9 else "O to","owner":name,"phone":f"09{12345670+i:08}"})
        slots=[{"slot_id":f"P{i:02}","vehicle_type":"Xe may" if i<=24 else "O to","status":"free"} for i in range(1,49)]
        today=datetime.now().astimezone(); sessions=[]
        for i in range(92):
            v=vehicles[i%len(vehicles)]; start=today-timedelta(days=(i%28)+1); start=start.replace(hour=8+i%9,minute=10,second=0,microsecond=0)
            hours=1+random.randrange(9 if v["vehicle_type"]=="O to" else 7); start-=timedelta(days=random.randrange(10)); end=start+timedelta(hours=hours); rate=20000 if v["vehicle_type"]=="O to" else 5000
            slot_number=random.randrange(1,25) if v["vehicle_type"]=="Xe may" else random.randrange(25,49)
            sessions.append({"session_id":f"LS-{i+1:04}","plate":v["plate"],"vehicle_type":v["vehicle_type"],"slot_id":f"P{slot_number:02}","check_in":start.isoformat(timespec="seconds"),"check_out":end.isoformat(timespec="seconds"),"fee":rate*hours,"status":"closed"})
        for i in range(13):
            v=vehicles[i]; slot=slots[i if i<9 else 24+(i-9)]; slot["status"]="occupied"
            rate=5000 if v["vehicle_type"]=="Xe may" else 20000
            sessions.append({"session_id":f"ACTIVE-{i+1:02}","plate":v["plate"],"vehicle_type":v["vehicle_type"],"slot_id":slot["slot_id"],"owner":v["owner"],"hourly_rate":rate,"check_in":(today-timedelta(hours=1+i*2)).isoformat(timespec="seconds"),"check_out":"","fee":0,"status":"active"})
        users=[{"username":"admin","password_hash":hashlib.sha256(b"123456").hexdigest(),"full_name":"Quản trị viên","role":"admin"},{"username":"khachhang","password_hash":hashlib.sha256(b"123456").hexdigest(),"full_name":"Nguyễn Minh Anh","role":"customer","phone":"0912345670"}]
        vehicles[0]["customer_username"]="khachhang"
        next(s for s in sessions if s["plate"]==vehicles[0]["plate"] and s["status"]=="active")["customer_username"]="khachhang"
        feedback=[{"feedback_id":f"FB-{i:03}","customer_name":name,"plate":"","category":category,"rating":rating,"comment":comment,"created_at":(today-timedelta(days=i)).isoformat(timespec="seconds"),"reply":"","replied_by":"","replied_at":""} for i,(name,category,rating,comment) in enumerate([( "Nguyễn Minh Anh","Nhan vien",5,"Nhân viên hướng dẫn nhanh, nhận xe không phải chờ lâu."),("Trần Gia Huy","Co so vat chat",4,"Bãi sạch và dễ tìm chỗ. Mong sớm có thêm mái che."),("Phạm Thu Hà","Thanh toan",5,"Chi phí rõ ràng, quy trình trả xe nhanh.")],1)]
        return {"users":users,"vehicles":vehicles,"slots":slots,"sessions":sessions,"rates":{},"prices":{"Xe may":5000,"O to":20000},"feedback":feedback}
    def read(self):
        try:
            with DATA_FILE.open("r",encoding="utf-8") as f: data=json.load(f)
            data.setdefault("feedback",[])
            if USER_FILE.exists():
                with USER_FILE.open("r",encoding="utf-8") as f: data["users"]=json.load(f)
            # Remove legacy staff accounts. Only administrator and customer logins remain.
            old_users=data["users"]
            data["users"]=[u for u in old_users if isinstance(u,dict) and u.get("role") in ("admin","customer")]
            # Link active and historical parking sessions to the customer's registered plate.
            owners={v.get("plate"):v.get("customer_username") for v in data.get("vehicles",[]) if isinstance(v,dict) and v.get("customer_username")}
            linked_sessions=False
            for session in data.get("sessions",[]):
                if isinstance(session,dict) and not session.get("customer_username") and session.get("plate") in owners:
                    session["customer_username"]=owners[session["plate"]]; linked_sessions=True
            migrated=old_users!=data["users"] or linked_sessions
            if migrated: self.write(data,backup=False)
            return self.validate_data(data)
        except FileNotFoundError: return self.demo_data()
        except (json.JSONDecodeError,OSError,ValueError) as exc: raise ValueError(f"Khong doc duoc JSON: {exc}") from exc
    def write(self,data,backup=True):
        self.validate_data(data)
        if backup and DATA_FILE.exists() and DATA_FILE.stat().st_size:
            stamp=datetime.now().strftime("%Y%m%d_%H%M%S"); (BACKUP_DIR/f"backup_{stamp}.json").write_bytes(DATA_FILE.read_bytes())
            backups=sorted(BACKUP_DIR.glob("backup_*.json"),key=lambda p:p.stat().st_mtime,reverse=True)
            for old in backups[20:]: old.unlink(missing_ok=True)
        temp=DATA_FILE.with_suffix(".tmp")
        with temp.open("w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)
        temp.replace(DATA_FILE)
        # Tai khoan duoc luu rieng theo quy dinh; van giu ban sao trong JSON tong de backup/restore tron ven.
        users_temp=USER_FILE.with_suffix(".tmp")
        with users_temp.open("w",encoding="utf-8") as f: json.dump(data["users"],f,ensure_ascii=False,indent=2)
        users_temp.replace(USER_FILE)
    def restore(self,path):
        with open(path,"r",encoding="utf-8") as f: data=json.load(f)
        # Older backups may still contain employee logins; keep only the supported roles.
        data["users"]=[u for u in data.get("users",[]) if isinstance(u,dict) and u.get("role") in ("admin","customer")]
        self.validate_data(data)
        self.write(data); return data
