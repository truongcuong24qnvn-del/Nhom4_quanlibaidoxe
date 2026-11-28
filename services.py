import hashlib, json, random, re, urllib.request
from datetime import date, datetime
from models import now_iso, new_id, CustomerFeedback
from config import RATE_API, BIKE_RATE, CAR_RATE

class ParkingService:
    VEHICLE_TYPES={"Xe may","O to"}
    SLOT_STATES={"free","occupied","maintenance"}
    SESSION_STATES={"active","closed"}
    PLATE=re.compile(r"^[0-9]{2}[A-Z]{1,2}[0-9]{0,2}-?[0-9.]{4,6}$")
    PHONE=re.compile(r"^0[0-9]{8,10}$")
    EMAIL=re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
    def __init__(self,storage): self.storage=storage; self.data=storage.read(); self.prices=self.data["prices"]
    def save(self): self.storage.write(self.data)
    @staticmethod
    def hash_password(password): return hashlib.sha256(password.encode("utf-8")).hexdigest()
    def login(self,username,password):
        hashed=self.hash_password(password)
        return next((u for u in self.data["users"] if u["username"]==username and u["password_hash"]==hashed),None)
    def change_password(self,username,old_password,new_password):
        user=next((u for u in self.data["users"] if u["username"]==username),None)
        if not user or user["password_hash"]!=self.hash_password(old_password): raise ValueError("Mat khau hien tai khong dung")
        if len(new_password)<6: raise ValueError("Mat khau moi can it nhat 6 ky tu")
        user["password_hash"]=self.hash_password(new_password); self.save()
    def update_customer_profile(self,username,full_name,phone):
        user=next((u for u in self.data["users"] if u["username"]==username and u["role"]=="customer"),None)
        if not user: raise ValueError("Tai khoan khach hang khong ton tai")
        full_name=full_name.strip(); phone=phone.strip()
        if len(full_name)<2: raise ValueError("Ho ten can it nhat 2 ky tu")
        if phone and not self.PHONE.fullmatch(phone): raise ValueError("So dien thoai khong hop le")
        user.update(full_name=full_name,phone=phone)
        for vehicle in self.customer_vehicles(username): vehicle.update(owner=full_name,phone=phone)
        self.save(); return user
    def create_user(self,username,password,name,role):
        username=username.strip(); name=name.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}",username): raise ValueError("Ten dang nhap can 3-24 ky tu, chi gom chu, so, cham, gach ngang hoac gach duoi")
        if any(u["username"].lower()==username.lower() for u in self.data["users"]): raise ValueError("Ten dang nhap da ton tai")
        if len(password)<6 or not name: raise ValueError("Nhap du thong tin, mat khau toi thieu 6 ky tu")
        if role not in {"admin","customer"}: raise ValueError("Vai tro khong hop le")
        self.data["users"].append({"username":username,"password_hash":self.hash_password(password),"full_name":name,"role":role}); self.save()
    def update_user(self,username,password,role,current_username):
        user=next((u for u in self.data["users"] if u["username"]==username),None)
        if not user: raise ValueError("Khong tim thay tai khoan")
        if role not in {"admin","customer"}: raise ValueError("Vai tro khong hop le")
        if password and len(password)<6: raise ValueError("Mat khau moi can it nhat 6 ky tu")
        if username==current_username and role!="admin": raise ValueError("Khong the ha quyen tai khoan dang dang nhap")
        if user["role"]=="admin" and role!="admin" and sum(u["role"]=="admin" for u in self.data["users"])<2:
            raise ValueError("Can giu lai it nhat mot tai khoan quan tri")
        user["role"]=role
        if password: user["password_hash"]=self.hash_password(password)
        self.save()
    def delete_user(self,username,current_username):
        user=next((u for u in self.data["users"] if u["username"]==username),None)
        if not user: raise ValueError("Khong tim thay tai khoan")
        if username==current_username: raise ValueError("Khong the xoa tai khoan dang dang nhap")
        if user["role"]=="admin" and sum(u["role"]=="admin" for u in self.data["users"])<2:
            raise ValueError("Can giu lai it nhat mot tai khoan quan tri")
        self.data["users"].remove(user); self.save()
    def register_customer(self,username,password,name,phone,plate,vehicle_type):
        """Create a customer login and link its first vehicle for private tracking."""
        username=username.strip(); name=name.strip(); phone=phone.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}",username): raise ValueError("Ten dang nhap can 3-24 ky tu, chi gom chu, so, cham, gach ngang hoac gach duoi")
        if any(u["username"].lower()==username.lower() for u in self.data["users"]): raise ValueError("Ten dang nhap da ton tai")
        if len(password)<6 or len(name)<2: raise ValueError("Nhap ho ten va mat khau toi thieu 6 ky tu")
        if vehicle_type not in self.VEHICLE_TYPES: raise ValueError("Loai xe khong hop le")
        plate=self.validate(plate,phone)
        user={"username":username,"password_hash":self.hash_password(password),"full_name":name,"role":"customer","phone":phone}
        vehicle=next((v for v in self.data["vehicles"] if v["plate"]==plate),None)
        if vehicle:
            if vehicle.get("customer_username") or vehicle["vehicle_type"]!=vehicle_type or vehicle.get("owner","").strip().casefold()!=name.casefold():
                raise ValueError("Bien so da duoc dang ky. Ten chu xe phai trung voi ho so hien co de lien ket tai khoan.")
            vehicle["customer_username"]=username
            if phone: vehicle["phone"]=phone
        else:
            vehicle={"id":new_id("V"),"plate":plate,"vehicle_type":vehicle_type,"owner":name,"phone":phone,"email":"","customer_username":username}
            self.data["vehicles"].append(vehicle)
        self.data["users"].append(user); self.save(); return user
    def register_customer_vehicle(self,username,plate,vehicle_type):
        user=next((u for u in self.data["users"] if u["username"]==username and u["role"]=="customer"),None)
        if not user: raise ValueError("Tai khoan khach hang khong ton tai")
        if vehicle_type not in self.VEHICLE_TYPES: raise ValueError("Loai xe khong hop le")
        plate=self.validate(plate,user.get("phone",""))
        vehicle=next((v for v in self.data["vehicles"] if v["plate"]==plate),None)
        if vehicle:
            if vehicle.get("customer_username") or vehicle["vehicle_type"]!=vehicle_type or vehicle.get("owner","").strip().casefold()!=user["full_name"].casefold():
                raise ValueError("Bien so da duoc dang ky. Ten chu xe phai trung voi ho so hien co de lien ket tai khoan.")
            vehicle["customer_username"]=username
            if user.get("phone"): vehicle["phone"]=user["phone"]
        else:
            vehicle={"id":new_id("V"),"plate":plate,"vehicle_type":vehicle_type,"owner":user["full_name"],"phone":user.get("phone",""),"email":"","customer_username":username}
            self.data["vehicles"].append(vehicle)
        self.save(); return vehicle
    def customer_vehicles(self,username):
        return [v for v in self.data["vehicles"] if v.get("customer_username")==username]
    def customer_sessions(self,username):
        plates={v["plate"] for v in self.customer_vehicles(username)}
        return sorted((s for s in self.data["sessions"] if s["plate"] in plates),key=lambda s:s["check_in"],reverse=True)
    def validate(self,plate,phone="",email=""):
        plate=plate.strip().upper().replace(" ","")
        if not self.PLATE.fullmatch(plate): raise ValueError("Bien so chua dung dinh dang")
        if phone and not self.PHONE.fullmatch(phone.strip()): raise ValueError("So dien thoai khong hop le")
        if email and not self.EMAIL.fullmatch(email.strip()): raise ValueError("Email khong hop le")
        return plate
    def add_vehicle(self,plate,vehicle_type,owner="",phone="",email=""):
        if vehicle_type not in self.VEHICLE_TYPES: raise ValueError("Loai xe khong hop le")
        plate=self.validate(plate,phone,email)
        if any(v["plate"]==plate for v in self.data["vehicles"]): raise ValueError("Bien so da ton tai")
        v={"id":new_id("V"),"plate":plate,"vehicle_type":vehicle_type,"owner":owner.strip(),"phone":phone.strip(),"email":email.strip()}; self.data["vehicles"].append(v); self.save(); return v
    def update_vehicle(self,old,plate,vehicle_type,owner,phone="",email=""):
        if vehicle_type not in self.VEHICLE_TYPES: raise ValueError("Loai xe khong hop le")
        if any(s["plate"]==old and s["status"]=="active" for s in self.data["sessions"]):
            raise ValueError("Khong sua ho so khi xe dang gui. Hay tra xe truoc de bao toan lich su.")
        plate=self.validate(plate,phone,email)
        if any(v["plate"]==plate and v["plate"]!=old for v in self.data["vehicles"]): raise ValueError("Bien so da ton tai")
        v=next((x for x in self.data["vehicles"] if x["plate"]==old),None)
        if not v: raise ValueError("Khong tim thay xe")
        v.update(plate=plate,vehicle_type=vehicle_type,owner=owner.strip(),phone=phone.strip(),email=email.strip() or v.get("email",""))
        self.save()
    def delete_vehicle(self,plate):
        if any(s["plate"]==plate and s["status"]=="active" for s in self.data["sessions"]): raise ValueError("Xe dang gui, khong the xoa")
        self.data["vehicles"]=[v for v in self.data["vehicles"] if v["plate"]!=plate]; self.save()
    def add_slot(self,slot_id,vehicle_type):
        if vehicle_type not in self.VEHICLE_TYPES: raise ValueError("Loai xe khong hop le")
        slot_id=slot_id.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{2,8}",slot_id): raise ValueError("Ma o gom 2-8 ky tu chu/so")
        if any(s["slot_id"]==slot_id for s in self.data["slots"]): raise ValueError("Ma o da ton tai")
        self.data["slots"].append({"slot_id":slot_id,"vehicle_type":vehicle_type,"status":"free"}); self.save()
    def delete_slot(self,slot_id):
        slot=next((s for s in self.data["slots"] if s["slot_id"]==slot_id),None)
        if not slot: raise ValueError("Khong tim thay vi tri")
        if slot["status"]=="occupied": raise ValueError("Khong the xoa vi tri dang co xe")
        if any(s["slot_id"]==slot_id for s in self.data["sessions"]): raise ValueError("Vi tri da co lich su gui xe, khong the xoa de bao toan bao cao")
        self.data["slots"].remove(slot); self.save()
    def toggle_maintenance(self,slot_id):
        slot=next((s for s in self.data["slots"] if s["slot_id"]==slot_id),None)
        if not slot or slot["status"]=="occupied": raise ValueError("Khong the sua o khong ton tai hoac dang co xe")
        slot["status"]="free" if slot["status"]=="maintenance" else "maintenance"; self.save()
    def check_in(self,plate,vehicle_type,owner="",phone=""):
        if vehicle_type not in self.VEHICLE_TYPES: raise ValueError("Loai xe khong hop le")
        plate=self.validate(plate,phone)
        if any(s["plate"]==plate and s["status"]=="active" for s in self.data["sessions"]): raise ValueError("Xe da co luot gui dang mo")
        vehicle=next((v for v in self.data["vehicles"] if v["plate"]==plate),None)
        if vehicle and vehicle["vehicle_type"]!=vehicle_type: raise ValueError(f"Bien so nay da duoc dang ky la {vehicle['vehicle_type']}. Hay chon dung loai xe.")
        slot=next((s for s in self.data["slots"] if s["status"]=="free" and s["vehicle_type"]==vehicle_type),None)
        if not slot: raise ValueError("Bai khong con o trong phu hop")
        if vehicle:
            vehicle.update(owner=owner.strip() or vehicle.get("owner",""),phone=phone.strip() or vehicle.get("phone",""))
            owner,phone=vehicle.get("owner",""),vehicle.get("phone","")
        else:
            vehicle={"id":new_id("V"),"plate":plate,"vehicle_type":vehicle_type,"owner":owner,"phone":phone,"email":""}
            self.data["vehicles"].append(vehicle)
        slot["status"]="occupied"
        session={"session_id":new_id("LS"),"plate":plate,"vehicle_type":vehicle_type,"slot_id":slot["slot_id"],"owner":owner,"hourly_rate":self.prices[vehicle_type],"check_in":now_iso(),"check_out":"","fee":0,"status":"active"}
        if vehicle.get("customer_username"): session["customer_username"]=vehicle["customer_username"]
        self.data["sessions"].append(session); self.save(); return session
    def calculate_fee(self,session,end_time=None):
        start=datetime.fromisoformat(session["check_in"]); end=datetime.fromisoformat(end_time) if end_time else datetime.now(start.tzinfo)
        seconds=max(0,(end-start).total_seconds()); hours=max(1,int(seconds//3600)+(1 if seconds%3600 else 0))
        rate=session.get("hourly_rate",self.prices[session["vehicle_type"]])
        return hours*rate,hours
    def check_out(self,session_id):
        s=next((x for x in self.data["sessions"] if x["session_id"]==session_id and x["status"]=="active"),None)
        if not s: raise ValueError("Khong tim thay luot dang gui")
        slot=next((x for x in self.data["slots"] if x["slot_id"]==s["slot_id"]),None)
        if not slot or slot["status"]!="occupied": raise ValueError("Trang thai o do khong dong bo. Hay kiem tra du lieu truoc khi thanh toan.")
        s["check_out"]=now_iso(); s["fee"],hours=self.calculate_fee(s,s["check_out"]); s["status"]="closed"; slot["status"]="free"
        self.save(); return s,hours
    def set_prices(self,bike,car):
        if bike<0 or car<0: raise ValueError("Don gia khong duoc am")
        self.prices.update({"Xe may":bike,"O to":car}); self.save()
    def get_revenue(self,start=None,end=None):
        try:
            if start: date.fromisoformat(start)
            if end: date.fromisoformat(end)
        except ValueError as exc: raise ValueError("Ngay can dung dinh dang YYYY-MM-DD") from exc
        if start and end and start>end: raise ValueError("Ngay bat dau phai truoc hoac bang ngay ket thuc")
        rows=[s for s in self.data["sessions"] if s["status"]=="closed"]
        if start: rows=[s for s in rows if s["check_out"][:10]>=start]
        if end: rows=[s for s in rows if s["check_out"][:10]<=end]
        return rows,sum(s["fee"] for s in rows)
    def fetch_rate(self,currency):
        req=urllib.request.Request(RATE_API,headers={"User-Agent":"ParkingCourseProject/1.0"})
        with urllib.request.urlopen(req,timeout=8) as response: payload=json.loads(response.read().decode("utf-8"))
        rate=payload.get("rates",{}).get(currency)
        if payload.get("result")!="success" or not isinstance(rate,(int,float)) or rate<=0: raise ValueError("API khong tra ty gia hop le")
        self.data["rates"][currency]={"rate":rate,"updated_at":now_iso(),"source":RATE_API}; self.save(); return self.data["rates"][currency]
    def generate_demo_vehicles(self,count=5):
        names=["Nguyen An","Tran Binh","Le Chi","Pham Dung","Vo Ha"]; used={v["plate"] for v in self.data["vehicles"]}
        for _ in range(count):
            while True:
                plate=f"59A{random.randint(1,9)}-{random.randint(100,999)}.{random.randint(10,99)}"
                if plate not in used: break
            used.add(plate); self.data["vehicles"].append({"id":new_id("V"),"plate":plate,"vehicle_type":"Xe may","owner":random.choice(names),"phone":"","email":""})
        self.save()
    def add_feedback(self,customer_name,category,rating,comment,plate="",customer_username=""):
        customer_name=customer_name.strip(); comment=comment.strip(); plate=plate.strip().upper()
        if customer_username:
            user=next((u for u in self.data["users"] if u["username"]==customer_username and u["role"]=="customer"),None)
            if not user: raise ValueError("Tai khoan khach hang khong hop le")
            owned={v["plate"] for v in self.customer_vehicles(customer_username)}
            if plate and plate not in owned: raise ValueError("Chi gui danh gia cho bien so da dang ky trong tai khoan")
            customer_name=user["full_name"]
        if len(customer_name)<2: raise ValueError("Nhap ten khach hang (toi thieu 2 ky tu)")
        if category not in {"Nhan vien","Co so vat chat","An toan","Thanh toan","Khac"}: raise ValueError("Nhom phan hoi khong hop le")
        if not isinstance(rating,int) or not 1<=rating<=5: raise ValueError("Diem danh gia phai tu 1 den 5 sao")
        if len(comment)<8 or len(comment)>600: raise ValueError("Noi dung can tu 8 den 600 ky tu")
        if plate and not self.PLATE.fullmatch(plate): raise ValueError("Bien so xe khong hop le")
        row=CustomerFeedback(new_id("FB"),customer_name,category,rating,comment,now_iso(),plate).to_dict()
        if customer_username: row["customer_username"]=customer_username
        self.data["feedback"].append(row); self.save(); return row
    def reply_feedback(self,feedback_id,reply,username):
        row=next((x for x in self.data["feedback"] if x["feedback_id"]==feedback_id),None)
        if not row: raise ValueError("Khong tim thay phan hoi")
        reply=reply.strip()
        if len(reply)<3 or len(reply)>600: raise ValueError("Phan hoi can tu 3 den 600 ky tu")
        row.update(reply=reply,replied_by=username,replied_at=now_iso()); self.save(); return row
    def delete_feedback(self,feedback_id):
        before=len(self.data["feedback"]); self.data["feedback"]=[x for x in self.data["feedback"] if x["feedback_id"]!=feedback_id]
        if len(self.data["feedback"])==before: raise ValueError("Khong tim thay phan hoi")
        self.save()
