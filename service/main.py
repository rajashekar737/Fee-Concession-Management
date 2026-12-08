from datetime import datetime, timezone
from pathlib import Path
import os
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import create_engine, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship

DB=Path(os.getenv('DB_PATH', str(Path(__file__).with_name('campushub.db'))))
DB.parent.mkdir(parents=True, exist_ok=True)
engine=create_engine(f"sqlite:///{DB}",connect_args={"check_same_thread":False})
Session=sessionmaker(bind=engine,expire_on_commit=False)
class Base(DeclarativeBase): pass
class Student(Base):
    __tablename__='students'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(120))
    admission_id:Mapped[str]=mapped_column(String(60),unique=True,index=True)
    class_name:Mapped[str]=mapped_column(String(40))
    section:Mapped[str]=mapped_column(String(10))
    is_active:Mapped[bool]=mapped_column(Boolean,default=True)
class Config(Base):
    __tablename__='configurations'
    id:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]=mapped_column(String(40),unique=True)
    name:Mapped[str]=mapped_column(String(120))
    custom_name:Mapped[Optional[str]]=mapped_column(String(120),nullable=True)
    discount_type:Mapped[str]=mapped_column(String(20))
    discount_method:Mapped[str]=mapped_column(String(30),default='Percentage')
    discount_value:Mapped[Optional[float]]=mapped_column(Float,nullable=True)
    is_active:Mapped[bool]=mapped_column(Boolean,default=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    updated_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Request(Base):
    __tablename__='concession_requests'
    id:Mapped[int]=mapped_column(primary_key=True)
    request_number:Mapped[str]=mapped_column(String(30),unique=True,index=True)
    student_id:Mapped[int]=mapped_column(ForeignKey('students.id'))
    configuration_id:Mapped[int]=mapped_column(Integer)
    student_name:Mapped[str]=mapped_column(String(120))
    admission_id:Mapped[str]=mapped_column(String(60))
    class_name:Mapped[str]=mapped_column(String(40))
    section:Mapped[str]=mapped_column(String(10))
    concession_name:Mapped[str]=mapped_column(String(120))
    discount_type:Mapped[str]=mapped_column(String(20))
    discount_method:Mapped[str]=mapped_column(String(30))
    discount_value:Mapped[float]=mapped_column(Float)
    remarks:Mapped[Optional[str]]=mapped_column(Text,nullable=True)
    status:Mapped[str]=mapped_column(String(20),default='Pending')
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    reviewed_at:Mapped[Optional[datetime]]=mapped_column(DateTime,nullable=True)
    reviewed_by:Mapped[Optional[str]]=mapped_column(String(120),nullable=True)
Base.metadata.create_all(engine)
def seed():
    with Session() as db:
        if not db.scalar(select(Student.id).limit(1)):
            for row in [('Rahul Sharma','STU-2026-001','Class 5','A'),('Priya Reddy','STU-2026-014','Class 5','B'),('Arjun Kumar','STU-2026-021','Class 6','A'),('Sneha Reddy','STU-2026-030','Class 5','A'),('Kiran Rao','STU-2026-042','Class 6','B'),('Ananya Sharma','STU-2026-055','Class 7','A')]:
                db.add(Student(name=row[0],admission_id=row[1],class_name=row[2],section=row[3]))
        if not db.scalar(select(Config.id).limit(1)):
            rows=[('GENERAL','General','Variable','Percentage',None,True),('SIBLING','Sibling Concession','Fixed','Percentage',30,True),('STAFF_WARD','Staff Ward Concession','Fixed','Percentage',25,True),('FINANCIAL','Financial Assistance','Variable','Fixed Amount',None,True),('EARLY_PAYMENT','Early Payment Discount','Fixed','Fixed Amount',2000,True),('CUSTOM','Custom Concession','Variable','Percentage',None,False)]
            for code,name,typ,method,val,active in rows: db.add(Config(code=code,name=name,discount_type=typ,discount_method=method,discount_value=val,is_active=active))
        if not db.scalar(select(Request.id).limit(1)):
            p=db.scalar(select(Student).where(Student.admission_id=='STU-2026-014'));a=db.scalar(select(Student).where(Student.admission_id=='STU-2026-021'))
            c1=db.scalar(select(Config).where(Config.code=='STAFF_WARD'));c2=db.scalar(select(Config).where(Config.code=='EARLY_PAYMENT'))
            db.add(Request(request_number='CON-001',student_id=p.id,configuration_id=c1.id,student_name=p.name,admission_id=p.admission_id,class_name=p.class_name,section=p.section,concession_name=c1.name,discount_type='Fixed',discount_method='Percentage',discount_value=25,status='Pending'))
            db.add(Request(request_number='CON-002',student_id=a.id,configuration_id=c2.id,student_name=a.name,admission_id=a.admission_id,class_name=a.class_name,section=a.section,concession_name=c2.name,discount_type='Fixed',discount_method='Fixed Amount',discount_value=2000,status='Approved'))
        db.commit()
seed()
app=FastAPI(title='CampusHub Fee Concession Service',version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
class ConfigCreate(BaseModel):
    custom_name: str = Field(min_length=2, max_length=120)
    discount_type: str
    discount_method: str = 'Percentage'
    discount_value: Optional[float] = None
    @model_validator(mode='after')
    def validate_values(self):
        if self.discount_type not in ('Fixed','Variable'):
            raise ValueError('Discount setup must be Fixed or Variable')
        if self.discount_type == 'Fixed':
            if self.discount_method not in ('Percentage','Fixed Amount') or self.discount_value is None or self.discount_value <= 0:
                raise ValueError('Enter a valid fixed discount value')
            if self.discount_method == 'Percentage' and self.discount_value > 100:
                raise ValueError('Percentage cannot exceed 100')
        return self
class ConfigUpdate(BaseModel):
    discount_type:str
    discount_method:str='Percentage'
    discount_value:Optional[float]=None
    custom_name:Optional[str]=None
    @model_validator(mode='after')
    def validate_values(self):
        if self.discount_type not in ('Fixed','Variable'): raise ValueError('Discount setup must be Fixed or Variable')
        if self.discount_type=='Fixed':
            if self.discount_method not in ('Percentage','Fixed Amount') or self.discount_value is None or self.discount_value<=0: raise ValueError('Enter a valid fixed discount value')
            if self.discount_method=='Percentage' and self.discount_value>100: raise ValueError('Percentage cannot exceed 100')
        return self
class RequestCreate(BaseModel):
    student_id:int
    configuration_id:int
    discount_method:str
    discount_value:float=Field(gt=0)
    remarks:Optional[str]=None
    @model_validator(mode='after')
    def validate_discount(self):
        if self.discount_method not in ('Percentage','Fixed Amount'): raise ValueError('Invalid discount method')
        if self.discount_method=='Percentage' and self.discount_value>100: raise ValueError('Percentage cannot exceed 100')
        return self
def cfg_out(c): return {'id':c.id,'code':c.code,'name':c.custom_name or c.name,'base_name':c.name,'custom_name':c.custom_name,'discount_type':c.discount_type,'discount_method':c.discount_method,'discount_value':c.discount_value,'is_active':c.is_active}
def req_out(r): return {'id':r.id,'request_number':r.request_number,'student_id':r.student_id,'configuration_id':r.configuration_id,'student_name':r.student_name,'admission_id':r.admission_id,'class_name':r.class_name,'section':r.section,'concession_name':r.concession_name,'discount_type':r.discount_type,'discount_method':r.discount_method,'discount_value':r.discount_value,'remarks':r.remarks,'status':r.status,'created_at':r.created_at.isoformat() if r.created_at else None,'reviewed_at':r.reviewed_at.isoformat() if r.reviewed_at else None,'reviewed_by':r.reviewed_by}
@app.get('/health')
def health(): return {'status':'ok','service':'fastapi'}
@app.get('/students')
def students(search:str='',class_name:str='',section:str=''):
    with Session() as db:
        q=select(Student).where(Student.is_active==True)
        if search:q=q.where((Student.name.ilike(f'%{search}%'))|(Student.admission_id.ilike(f'%{search}%')))
        if class_name:q=q.where(Student.class_name==class_name)
        if section:q=q.where(Student.section==section)
        return [{'id':s.id,'name':s.name,'admission_id':s.admission_id,'class_name':s.class_name,'section':s.section} for s in db.scalars(q.order_by(Student.class_name,Student.section,Student.name)).all()]
@app.get('/configurations')
def configurations():
    with Session() as db:return [cfg_out(c) for c in db.scalars(select(Config).order_by(Config.id)).all()]
@app.post('/configurations')
def create_configuration(payload: ConfigCreate):
    with Session() as db:
        name = payload.custom_name.strip()
        if not name:
            raise HTTPException(422, 'Enter a custom concession name')
        existing = db.scalar(select(Config).where(Config.custom_name == name))
        if existing:
            raise HTTPException(409, 'A custom concession with this name already exists')
        c = Config(
            code=f'CUSTOM_{int(datetime.now().timestamp() * 1000)}',
            name=name,
            custom_name=name,
            discount_type=payload.discount_type,
            discount_method=payload.discount_method,
            discount_value=payload.discount_value if payload.discount_type == 'Fixed' else None,
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(c)
        db.commit()
        db.refresh(c)
        return cfg_out(c)

@app.put('/configurations/{config_id}')
def update_configuration(config_id:int,payload:ConfigUpdate):
    with Session() as db:
        c=db.get(Config,config_id)
        if not c:raise HTTPException(404,'Configuration not found')
        if c.code=='CUSTOM' and not (payload.custom_name or '').strip():raise HTTPException(422,'Enter a custom concession name')
        c.discount_type=payload.discount_type;c.discount_method=payload.discount_method;c.discount_value=payload.discount_value if payload.discount_type=='Fixed' else None
        if c.code=='CUSTOM':c.custom_name=payload.custom_name.strip()
        c.is_active=True;c.updated_at=datetime.utcnow();db.commit();db.refresh(c);return cfg_out(c)
@app.delete('/configurations/{config_id}')
def delete_configuration(config_id:int):
    with Session() as db:
        c=db.get(Config,config_id)
        if not c:raise HTTPException(404,'Configuration not found')
        c.is_active=False;c.updated_at=datetime.utcnow();db.commit();return {'message':'Configuration removed from new allocations'}
@app.get('/requests')
def requests(status:Optional[str]=Query(default=None)):
    with Session() as db:
        q=select(Request)
        if status:q=q.where(Request.status==status)
        return [req_out(r) for r in db.scalars(q.order_by(Request.id.desc())).all()]
@app.post('/requests')
def create_request(payload:RequestCreate):
    with Session() as db:
        s=db.get(Student,payload.student_id);c=db.get(Config,payload.configuration_id)
        if not s or not s.is_active:raise HTTPException(404,'Student not found or inactive')
        if not c or not c.is_active:raise HTTPException(400,'Only saved active concession configurations can be allocated')
        if c.discount_type=='Fixed':
            method=c.discount_method;value=c.discount_value
        else:method=payload.discount_method;value=payload.discount_value
        if method=='Percentage' and value>100:raise HTTPException(422,'Percentage cannot exceed 100')
        last=db.scalar(select(Request).order_by(Request.id.desc()).limit(1))
        seq=(last.id+1) if last else 1
        r=Request(request_number=f'CON-{seq:03d}',student_id=s.id,configuration_id=c.id,student_name=s.name,admission_id=s.admission_id,class_name=s.class_name,section=s.section,concession_name=c.custom_name or c.name,discount_type=c.discount_type,discount_method=method,discount_value=value,remarks=payload.remarks,status='Pending')
        db.add(r);db.commit();db.refresh(r);return req_out(r)
def review(request_id:int,status:str):
    with Session() as db:
        r=db.get(Request,request_id)
        if not r:raise HTTPException(404,'Request not found')
        if r.status!='Pending':raise HTTPException(409,'Only Pending requests can be reviewed')
        r.status=status;r.reviewed_at=datetime.utcnow();r.reviewed_by='Demo Administrator';db.commit();db.refresh(r);return req_out(r)
@app.post('/requests/{request_id}/approve')
def approve(request_id:int):return review(request_id,'Approved')
@app.post('/requests/{request_id}/reject')
def reject(request_id:int):return review(request_id,'Rejected')
