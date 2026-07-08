from fastapi import FastAPI, HTTPException, Depends, status
from database import get_db, Base
from sqlalchemy.orm import Session
from sqlalchemy import text, Column, Integer, String


app = FastAPI()

@app.get("/database")
def get_database(db : Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Lỗi kết nỗi")
    else:
        return{
            "message": "Kết nối thành công"
        }
        
class ShipmentModel(Base):
    __tablename__ = "shipments"
    
    shipment_id = Column(Integer, primary_key=True, autoincrement=True)
    shipment_name = Column(String(100), nullable=False)
    shipment_age = Column(Integer)

class ShipmentResponse(Base):
    shipment_id: int
    shipment_name: str
    shipment_age: int
    
@app.get("/shipments/{shipment_id}", status_code=status.HTTP_200_OK, response_model=ShipmentResponse)
def get_shipment(shipment_id:int, db: Session = Depends(get_db)):
    try:
        shipment = db.query(ShipmentModel).filter(ShipmentModel.shipment_id == shipment_id).first()
        
    except Exception as e:
        print(e)
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Lỗi kết nối"
        )
    if shipment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy"
            )
    return shipment

# Phần 1: Phân tích Input/Output
# Input:

# shipment_id: path parameter, kiểu int, truyền qua URL (/shipments/5)

# Output thành công (200 OK):
# json{
#   "shipment_id": 5,
#   "shipment_name": "Vận đơn ABC",
#   "shipment_age": 3
# }
# Output thất bại (404 Not Found):
# json{
#   "detail": "Không tìm thấy mã vận đơn với ID: 5"
# }

# Phần 2: So sánh & Lựa chọn giải pháp
# Tiêu chí so sánhGiải pháp 1: .all() + lọc PythonGiải pháp 2: .filter().first()Số bản ghi kéo lên RAMToàn bộ 100.000 bản ghiChỉ 1 bản ghi duy nhấtCâu SQL sinh raSELECT * FROM shipments (không LIMIT)SELECT * FROM shipments WHERE shipment_id = %s LIMIT 1Tốc độ khi data phình toGiảm tuyến tính theo O(n) — 100k bản ghi giờ chậm, 1 triệu bản ghi sẽ rất chậm, có thể timeoutGần như không đổi — MySQL dùng index trên PRIMARY KEY nên độ phức tạp O(log n) hoặc O(1)Tải RAM Server PythonRất lớn — Python phải deserialize toàn bộ 100k object ORM trước khi lọcRất nhỏ — chỉ 1 objectTải Database (I/O, Network)Cao — MySQL phải đọc toàn bảng, đẩy toàn bộ qua network tới appThấp — MySQL tự lọc, chỉ trả 1 dòng qua networkBối cảnh phù hợpKhi thực sự cần lấy danh sách nhiều bản ghi để xử lý (ví dụ export report)Khi chỉ cần kiểm tra tồn tại hoặc lấy đúng 1 bản ghi theo khóa/điều kiện duy nhất
# Kết luận: Dùng .filter().first() vì việc lọc nên được đẩy xuống tầng Database — nơi có index và engine tối ưu hóa truy vấn (query planner) — thay vì kéo toàn bộ dữ liệu thô lên tầng ứng dụng rồi mới lọc bằng vòng lặp Python. Cách 1 lãng phí băng thông network, RAM server, và không tận dụng được index, hiệu năng sẽ suy giảm nghiêm trọng khi dữ liệu tăng trưởng — trong khi cách 2 giữ hiệu năng ổn định gần như không phụ thuộc vào kích thước bảng.