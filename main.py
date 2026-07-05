from typing import Optional
from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field

app = FastAPI()

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str = Field(default="ACTIVE")

class CarrierUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=3)
    max_weight_capacity: Optional[int] = Field(None, gt=0)
    status: Optional[str] = None

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str = Field(..., min_length=1)
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: str

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

@app.post("/carriers", status_code=status.HTTP_201_CREATED)
def create_carrier(carrier_in: CarrierCreate):
    if carrier_in.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        
    if any(c["code"].lower() == carrier_in.code.lower() for c in carriers):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Carrier code already exists")
    
    new_id = carriers[-1]["id"] + 1 if carriers else 1
    new_carrier = {
        "id": new_id,
        "code": carrier_in.code,
        "name": carrier_in.name,
        "max_weight_capacity": carrier_in.max_weight_capacity,
        "status": carrier_in.status
    }
    carriers.append(new_carrier)
    return {"message": "Carrier created successfully", "data": new_carrier}

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_weight: Optional[int] = Query(None, gt=0)
):
    result = []
    for c in carriers:
        match = True
        if keyword:
            k = keyword.lower()
            if k not in c["name"].lower() and k not in c["code"].lower():
                match = False
        if status and c["status"] != status:
            match = False
        if min_weight and c["max_weight_capacity"] < min_weight:
            match = False
        if match:
            result.append(c)
    return result

@app.get("/carriers/{carrier_id}")
def get_carrier_by_id(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_in: CarrierUpdate):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")
    
    if carrier_in.status and carrier_in.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        
    if carrier_in.name is not None:
        carrier["name"] = carrier_in.name
    if carrier_in.max_weight_capacity is not None:
        carrier["max_weight_capacity"] = carrier_in.max_weight_capacity
    if carrier_in.status is not None:
        carrier["status"] = carrier_in.status
        
    return {"message": "Carrier updated successfully", "data": carrier}

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")
    
    for i in range(len(carriers)):
        if carriers[i]["id"] == carrier_id:
            carriers.pop(i)
            break
            
    return {"message": f"Carrier with ID {carrier_id} deleted successfully"}

@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(shipment_in: ShipmentCreate):
    if shipment_in.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid shift")
        
    carrier = next((c for c in carriers if c["id"] == shipment_in.carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier assigned to shipment does not exist.")
    
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Carrier is not ACTIVE")
        
    if shipment_in.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Overweight capacity limit")
        
    is_conflict = any(
        s["carrier_id"] == shipment_in.carrier_id and 
        s["dispatch_date"] == shipment_in.dispatch_date and 
        s["shift"] == shipment_in.shift 
        for s in shipments
    )
    if is_conflict:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Schedule conflict for this carrier")
        
    new_id = shipments[-1]["id"] + 1 if shipments else 1
    new_shipment = {
        "id": new_id,
        "carrier_id": shipment_in.carrier_id,
        "order_reference": shipment_in.order_reference,
        "total_weight": shipment_in.total_weight,
        "dispatch_date": shipment_in.dispatch_date,
        "shift": shipment_in.shift
    }
    shipments.append(new_shipment)
    return {"message": "Shipment dispatched successfully", "data": new_shipment}

@app.get("/shipments")
def get_all_shipments():
    return shipments